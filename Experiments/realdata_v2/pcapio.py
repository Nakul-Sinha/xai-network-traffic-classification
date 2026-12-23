"""
Reading real captures for the version-2 real-packet study.

Changes from realdata/pcap_bytelevel.py and realdata/ustc_bytelevel.py:
  - any common link type (raw IP, Ethernet with or without one VLAN tag, Linux cooked), pcap or pcapng;
  - Ethernet padding is cut at the IP total length, and IP fragments without a TCP header are skipped;
  - packets are sampled uniformly over every file of a class (v1 took the first N packets of the first file);
  - every packet carries its bidirectional flow key, so train/test can be split by flow.
"""
import os
import numpy as np
from scapy.utils import RawPcapReader
from scapy.all import IP

# link type -> offset of the IP header in the frame (Ethernet handled separately)
_IP_OFFSET = {101: 0, 228: 0, 12: 0, 14: 0, 113: 16, 276: 20, 0: 4}


def _ip_from_frame(data, linktype):
    if linktype == 1:  # Ethernet
        et, off = data[12:14], 14
        if et == b"\x81\x00":
            et, off = data[16:18], 18
        if et != b"\x08\x00":
            return None
    else:
        off = _IP_OFFSET.get(linktype)
        if off is None:
            return None
    ip = data[off:]
    if len(ip) < 40 or ip[0] >> 4 != 4 or ip[9] != 6:
        return None
    if ((ip[6] & 0x1F) << 8 | ip[7]) != 0:  # non-first fragment: no TCP header
        return None
    ihl = (ip[0] & 0x0F) * 4
    if ihl < 20:
        return None
    tot = int.from_bytes(ip[2:4], "big")
    if ihl + 20 <= tot <= len(ip):
        ip = ip[:tot]  # drop link-layer padding
    if len(ip) < ihl + 20:
        return None
    dofs = (ip[ihl + 12] >> 4) * 4
    if dofs < 20 or len(ip) < ihl + dofs:
        return None
    return bytes(ip)


def flow_key(ip):
    """Bidirectional 5-tuple key from raw IPv4/TCP bytes."""
    ihl = (ip[0] & 0x0F) * 4
    a = ip[12:16] + ip[ihl:ihl + 2]
    b = ip[16:20] + ip[ihl + 2:ihl + 4]
    return (a + b) if a <= b else (b + a)


def scan_file(path, max_scan=400_000):
    """Return (list of raw IP packets, list of flow keys) for every IPv4/TCP packet in the file."""
    pk, keys = [], []
    with RawPcapReader(path) as rd:
        default_lt = getattr(rd, "linktype", None)
        for i, (data, meta) in enumerate(rd):
            if i >= max_scan:
                break
            lt = getattr(meta, "linktype", None)
            lt = default_lt if lt is None else lt
            ip = _ip_from_frame(data, lt)
            if ip is not None:
                pk.append(ip)
                keys.append(flow_key(ip))
    return pk, keys


def load_classes(spec, root, cap, seed=0, max_scan=400_000, min_packets=1, min_flows=1, cap_per_flow=None,
                 merge_files=True):
    """spec: {class_id: [relative pcap paths]}. Samples `cap` packets per class uniformly over all its files.

    A class with fewer than `min_packets` IPv4/TCP packets or `min_flows` flows is dropped (some
    captures are almost all UDP or ICMP) and reported in stats with "dropped". Class ids of the kept
    classes are renumbered 0..K-1 in the original order.
    Round 3: `merge_files` identifies a flow by its bidirectional 5-tuple across all files of a class
    (one connection split over several capture files stays one flow), and `cap_per_flow` limits how
    many packets one flow may contribute, so no class is dominated by a single long flow.
    Returns raw packet bytes, labels, flow ids (ints, unique per class), and per-class stats.
    """
    rng = np.random.default_rng(seed)
    raws, ys, fids, stats = [], [], [], {}
    flow_ids = {}
    newc = 0
    for c, files in spec.items():
        pool, pool_keys = [], []
        for fn in files:
            p, k = scan_file(os.path.join(root, fn), max_scan)
            pool += p
            pool_keys += ([kk for kk in k] if merge_files else [(fn, kk) for kk in k])
        nflows_all = len(set(pool_keys))
        order = rng.permutation(len(pool))
        take, per = [], {}
        for i in order:
            if len(take) >= cap:
                break
            kf = pool_keys[i]
            if cap_per_flow and per.get(kf, 0) >= cap_per_flow:
                continue
            per[kf] = per.get(kf, 0) + 1
            take.append(i)
        nflows = len(per)
        if len(take) < max(min_packets, 1) or nflows < min_flows:
            stats[c] = {"files": files, "tcp_packets_scanned": len(pool), "flows": nflows_all,
                        "flows_after_cap": nflows, "packets_after_cap": len(take), "dropped": True}
            continue
        c_orig, c = c, newc
        newc += 1
        take = np.sort(np.array(take))
        for i in take:
            raws.append(pool[i])
            ys.append(c)
            fids.append(flow_ids.setdefault((c, pool_keys[i]), len(flow_ids)))
        stats[c_orig] = {"files": files, "tcp_packets_scanned": len(pool), "flows": nflows_all, "label": c,
                         "sampled": int(len(take)), "flows_sampled": nflows,
                         "largest_flow_share": round(max(per.values()) / len(take), 3)}
    return raws, np.array(ys), np.array(fids), stats


def flow_split_v3(y, fids, seed, frac=0.7, min_train_flows=5, min_test_flows=2):
    """Class-stratified split by flow COUNT: about `frac` of each class's flows go to training
    (at least `min_train_flows`, and at least `min_test_flows` to test); among 64 random flow orders
    the one whose packet share is closest to `frac` is kept. Classes that cannot meet the minimums are
    rejected upstream by `load_classes(min_flows=...)`."""
    rng = np.random.default_rng(seed)
    tr, te, notes = [], [], {}
    for c in np.unique(y):
        idx = np.where(y == c)[0]
        flows = np.unique(fids[idx])
        nf = len(flows)
        k = int(round(frac * nf))
        k = min(max(k, min_train_flows), nf - min_test_flows)
        if k < 1:
            raise ValueError(f"class {c}: {nf} flows cannot be split")
        sizes = {f: int((fids[idx] == f).sum()) for f in flows}
        best = None
        for _ in range(64):
            chosen = set(rng.permutation(flows)[:k])
            share = sum(sizes[f] for f in chosen) / len(idx)
            if best is None or abs(share - frac) < abs(best[0] - frac):
                best = (share, chosen)
        share, tr_flows = best
        for i in idx:
            (tr if fids[i] in tr_flows else te).append(i)
        notes[int(c)] = {"flows": int(nf), "train_flows": int(k), "train_share": round(share, 3)}
    tr, te = np.array(sorted(tr)), np.array(sorted(te))
    rng.shuffle(tr); rng.shuffle(te)
    return tr, te, notes


def flow_split(y, fids, seed, frac=0.7):
    """Class-stratified split by flow: no flow appears in both train and test.

    Flows of each class are shuffled and assigned to train until it holds about `frac` of that
    class's packets. A class with a single flow cannot be split by flow; it is split in time
    (first `frac` of its packets to train), and reported in the returned notes.
    """
    rng = np.random.default_rng(seed)
    tr, te, notes = [], [], {}
    for c in np.unique(y):
        idx = np.where(y == c)[0]
        flows = np.unique(fids[idx])
        if len(flows) < 2:
            cut = int(frac * len(idx))
            tr += list(idx[:cut]); te += list(idx[cut:])
            notes[int(c)] = "single flow: split in time"
            continue
        sizes = {f: int((fids[idx] == f).sum()) for f in flows}
        target = frac * len(idx)
        best = None
        for _ in range(64):  # several random flow orders; keep the one closest to the target share
            order = rng.permutation(flows)
            acc, chosen = 0, set()
            for f in order[:-1]:  # the last flow in the order always goes to test
                if acc >= target:
                    break
                chosen.add(f); acc += sizes[f]
            if best is None or abs(acc - target) < abs(best[0] - target):
                best = (acc, chosen)
        acc, tr_flows = best
        for i in idx:
            (tr if fids[i] in tr_flows else te).append(i)
        notes[int(c)] = {"flows": int(len(flows)), "train_flows": len(tr_flows),
                         "train_share": round(acc / len(idx), 3)}
    tr, te = np.array(sorted(tr)), np.array(sorted(te))
    rng.shuffle(tr); rng.shuffle(te)
    return tr, te, notes


def to_scapy(raws):
    return [IP(r) for r in raws]
