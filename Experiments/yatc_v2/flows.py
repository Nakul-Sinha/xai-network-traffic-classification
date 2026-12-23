"""
Flow inputs for YaTC and a flow-level PacketDO.

MFR (multi-level flow representation) follows data_process.py of the YaTC release: the first five
packets of a flow, each as 80 bytes of IP+TCP header (options included, truncated or zero-padded)
followed by 240 bytes of payload, giving 1600 bytes shown as a 40x40 matrix. Addresses are zeroed
when mask="ip" (the main setting, as for the byte CNN).

Flow-level PacketDO: do(F := donor) on a flow copies field F from a donor flow drawn from the pooled,
class-agnostic set of flows, packet by packet (packet k takes the value of the donor's packet k, or
of its last packet if the donor is shorter), so values that are constant within a flow stay constant
and values that evolve keep a realistic trajectory. Where the donor packet lacks the field (no
payload, no timestamp option) the value is drawn from the pooled packet-level marginal. Every
rewritten packet is rebuilt so lengths and checksums are recomputed.
"""
import os
import numpy as np
from scapy.all import IP, Raw

from packetdo import fields as F, operator as op
from packetdo.sampler import PooledSampler
from realdata_v2 import fieldmap as FM, pcapio

HDR, PAY, NPK = 80, 240, 5


def load_flows(spec, root, cap_flows, seed=0, max_scan=400_000, min_flows=10):
    """spec {class_id: [pcap paths]} -> (flows: list of lists of raw IP packets, y, stats).

    A flow is a bidirectional TCP 5-tuple, merged across the files of a class (captures split over
    several files); its first five packets in capture order are
    kept. Up to `cap_flows` flows per class are sampled uniformly.
    """
    rng = np.random.default_rng(seed)
    flows, ys, stats, newc = [], [], {}, 0
    for c, files in spec.items():
        pool = {}
        for fn in files:
            pk, keys = pcapio.scan_file(os.path.join(root, fn), max_scan)
            for p, k in zip(pk, keys):
                lst = pool.setdefault(k, [])  # one flow per 5-tuple across all files of the class (round 3)
                if len(lst) < NPK:
                    lst.append(p)
        fl = list(pool.values())
        if len(fl) < min_flows:
            stats[c] = {"files": files, "flows": len(fl), "dropped": True}
            continue
        take = rng.choice(len(fl), size=min(cap_flows, len(fl)), replace=False)
        for i in sorted(take):
            flows.append(fl[i]); ys.append(newc)
        stats[c] = {"files": files, "flows": len(fl), "sampled": int(len(take)), "label": newc,
                    "mean_packets": float(np.mean([len(fl[i]) for i in take]))}
        newc += 1
    return flows, np.array(ys), stats


def _split(ipb):
    """IP packet bytes -> (header bytes, payload bytes) as YaTC separates them."""
    ihl = (ipb[0] & 0x0F) * 4
    dofs = (ipb[ihl + 12] >> 4) * 4
    return ipb[:ihl + dofs], ipb[ihl + dofs:]


def mfr(flow, mask="ip"):
    """flow: list of raw IP packets (bytes) -> (1600,) uint8 MFR and (1600,) region map."""
    m = np.zeros(NPK * (HDR + PAY), dtype=np.uint8)
    lab = np.full(NPK * (HDR + PAY), FM.RID["pad"], dtype=np.int16)
    for k, ipb in enumerate(flow[:NPK]):
        h, p = _split(ipb)
        o = k * (HDR + PAY)
        hb = np.frombuffer(h[:HDR], dtype=np.uint8)
        m[o:o + len(hb)] = hb
        lab[o:o + HDR] = FM.region_map(h, HDR)
        pb = np.frombuffer(p[:PAY], dtype=np.uint8)
        m[o + HDR:o + HDR + len(pb)] = pb
        lab[o + HDR:o + HDR + len(pb)] = FM.RID["payload"]
        for r in FM.MASKS[mask]:
            m[o:o + HDR][lab[o:o + HDR] == FM.RID[r]] = 0
    return m, lab


def batch(flows, mask="ip"):
    """-> float32 (n, 1, 40, 40) scaled to [-1, 1] as YaTC's Normalize(0.5, 0.5), and (n, 1600) maps."""
    ms, ls = zip(*(mfr(f, mask) for f in flows))
    X = (np.stack(ms).astype(np.float32) / 255.0 - 0.5) / 0.5
    return X.reshape(-1, 1, 40, 40), np.stack(ls)


def to_scapy(flows):
    return [[IP(p) for p in f] for f in flows]


def as_bytes(sflows):
    return [[bytes(p) for p in f] for f in sflows]


class FlowSampler:
    """Donor flows from the pooled (class-agnostic) set, with a packet-level fallback pool."""

    def __init__(self, sflows, seed=0):
        self.rng = np.random.default_rng(seed)
        self.flows = sflows
        self.packet = PooledSampler([p for f in sflows for p in f], seed=seed + 7)

    def donor(self):
        return self.flows[self.rng.integers(0, len(self.flows))]


def flow_apply(sflows, field_names, sampler):
    """Flow-level do(): drop-in replacement for benchmark.groundtruth._apply on lists of flows."""
    if not field_names:
        return sflows
    out = []
    for fl in sflows:
        new = [p.copy() for p in fl]
        changed = [False] * len(fl)
        for fn in field_names:
            d = sampler.donor()
            for k, p in enumerate(new):
                if not F.field_present(p, fn):
                    continue
                dp = d[min(k, len(d) - 1)]
                v = F.REGISTRY[fn].get(dp) if F.field_present(dp, fn) else sampler.packet.draw(fn)
                if v is not None:
                    F.REGISTRY[fn].set(p, v)
                    changed[k] = True
        out.append([op._rebuild(p) if ch else p for p, ch in zip(new, changed)])
    return out


def flow_apply_ctrl(sflows, field_names, sampler):
    """Flow-level counterpart of benchmark.groundtruth._apply_ctrl (round 3).

    Returns (full, cs_only, direct, changed) over flows: `full` is the flow-level PacketDO result
    (drawn exactly as `flow_apply`), `cs_only` the original flow whose rebuilt packets carry the
    intervention's recomputed checksums, `direct` the intervened flow with the original checksums
    restored, and `changed` whether any packet's field value actually changed, per flow.
    """
    from benchmark.groundtruth import _set_chk
    if not field_names:
        return sflows, sflows, sflows, np.zeros(len(sflows), bool)
    full, cs, direct, changed = [], [], [], []
    for fl in sflows:
        new = [p.copy() for p in fl]
        touched = [False] * len(fl)
        ch = False
        for fn in field_names:
            d = sampler.donor()
            for k, p in enumerate(new):
                if not F.field_present(p, fn):
                    continue
                dp = d[min(k, len(d) - 1)]
                v = F.REGISTRY[fn].get(dp) if F.field_present(dp, fn) else sampler.packet.draw(fn)
                if v is not None:
                    ch = ch or (F.REGISTRY[fn].get(p) != v)
                    F.REGISTRY[fn].set(p, v)
                    touched[k] = True
        f_out, c_out, d_out = [], [], []
        for p0, p, t in zip(fl, new, touched):
            if t:
                q = op._rebuild(p)
                f_out.append(q)
                c_out.append(_set_chk(p0.copy(), q))
                d_out.append(_set_chk(q.copy(), p0))
            else:
                f_out.append(p0); c_out.append(p0); d_out.append(p0)
        full.append(f_out); cs.append(c_out); direct.append(d_out); changed.append(ch)
    return full, cs, direct, np.array(changed)
