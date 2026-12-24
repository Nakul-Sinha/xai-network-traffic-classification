"""
Comparison operators for the version-2 study.

The paper compared PacketDO with one alternative, zero-masking without recomputation. Two
further questions are whether PacketDO beats the obvious stronger baselines, and whether its outputs
are actually realistic. This module puts five operators behind one interface so every experiment can
swap them:

  packetdo   resample F from its pooled, class-agnostic marginal, then recompute dependent fields
             (the paper's operator, unchanged)
  zero_mask  overwrite F's bytes with 0x00, recompute nothing (the paper's baseline; breaks checksums)
  zero_fix   set F := 0 (or all-zero payload of the same length), then recompute dependent fields:
             protocol-valid, but the value itself may never occur on a network (TTL 0, port 0)
  mean_fix   set F := its marginal mean (numeric fields) or mode (flags, addresses, payload),
             then recompute: the classic imputation baseline
  cond_knn   resample F from packets that are close on every OTHER field (k nearest neighbours in
             a parsed-feature space), then recompute: an estimate of P(F | rest), the "true to the
             data" operator that keeps F consistent with correlated fields
  cond_group resample F from packets of the same group (flow or host id supplied by the caller),
             then recompute; for real captures, where flows exist

Every operator returns scapy IP packets. zero_mask packets are re-parsed from the masked bytes,
so they keep their stale checksums when serialised again.
"""
from collections import Counter, defaultdict
import numpy as np
from scapy.all import IP, TCP, Raw

from . import fields as F, operator as op
from .sampler import PooledSampler

OPERATORS = ["packetdo", "zero_mask", "zero_fix", "mean_fix", "cond_knn", "cond_group"]

_NUMERIC_MEAN = {"ip.ttl", "ip.id", "tcp.sport", "tcp.seq", "tcp.ack", "tcp.window", "tcp.ts"}


def _zero_value(name, pkt):
    f = F.REGISTRY[name]
    if name == "payload":
        return b"\x00" * len(F._get_payload(pkt))
    if f.kind == "address":
        return "0.0.0.0"
    return 0


def _hashable(v):
    return bytes(v) if isinstance(v, (bytes, bytearray)) else (int(v) if not isinstance(v, str) else v)


class OperatorSet:
    """Holds the statistics each operator needs, fitted once on a pool of packets."""

    def __init__(self, packets, seed=0, featurize=None, groups=None, k=25):
        self.rng = np.random.default_rng(seed)
        self.pooled = PooledSampler(packets, seed=seed)
        self.pool_pkts = packets
        self.center = {}
        for name, vals in self.pooled.pool.items():
            if not vals:
                continue
            if name in _NUMERIC_MEAN:
                self.center[name] = int(round(float(np.mean([int(v) for v in vals]))))
            else:
                self.center[name] = Counter(_hashable(v) for v in vals).most_common(1)[0][0]
        # conditional (kNN) operator: neighbours in feature space with field F's own columns removed
        self.featurize = featurize
        self.k = k
        self._feat = None
        if featurize is not None:
            self._feat = np.stack([featurize(p) for p in packets]).astype(np.float64)
            mu, sd = self._feat.mean(0), self._feat.std(0)
            sd[sd == 0] = 1.0
            self._mu, self._sd = mu, sd
            self._z = (self._feat - mu) / sd
        # group operator: values of each field per group
        self.groups = groups
        self.by_group = None
        if groups is not None:
            self.by_group = defaultdict(lambda: defaultdict(list))
            for p, g in zip(packets, groups):
                for name in F.INTERVENABLE:
                    if F.field_present(p, name):
                        v = F.REGISTRY[name].get(p)
                        if v is not None:
                            self.by_group[g][name].append(v)

    # ------------------------------------------------------------------ helpers
    def _knn_donor(self, pkt, name, drop_cols):
        z = (self.featurize(pkt) - self._mu) / self._sd
        keep = [i for i in range(len(z)) if i not in drop_cols]
        d = ((self._z[:, keep] - z[keep]) ** 2).sum(1)
        nn = np.argpartition(d, min(self.k, len(d) - 1))[: self.k]
        for _ in range(8):  # donors that lack the field are skipped
            donor = self.pool_pkts[int(self.rng.choice(nn))]
            if F.field_present(donor, name):
                return F.REGISTRY[name].get(donor)
        return None

    # ------------------------------------------------------------------ main entry
    def apply(self, packets, names, operator, group_of=None, drop_cols=None):
        """Apply `operator` to every field in `names` on every packet. Returns new scapy packets.

        group_of: per-packet group ids (cond_group). drop_cols: {field: [feature columns]} giving the
        featurizer columns that encode each field (cond_knn excludes them from the distance).
        """
        if not names:
            return packets
        out = []
        for i, pk in enumerate(packets):
            present = [n for n in names if F.field_present(pk, n)]
            if not present:
                out.append(pk)
                continue
            if operator == "zero_mask":
                raw = bytes(pk)
                for n in present:
                    raw = op.zero_mask_bytes(IP(raw), n)
                out.append(IP(raw))
                continue
            p = pk.copy()
            for n in present:
                if operator == "packetdo":
                    v = self.pooled.draw(n)
                elif operator == "zero_fix":
                    v = _zero_value(n, p)
                elif operator == "mean_fix":
                    v = self.center.get(n)
                    if n == "payload" and v is not None:
                        v = bytes(v)
                elif operator == "cond_knn":
                    cols = set()
                    for m in names:  # exclude every intervened field from the distance
                        cols |= set((drop_cols or {}).get(m, []))
                    v = self._knn_donor(pk, n, cols)
                elif operator == "cond_group":
                    vals = self.by_group[group_of[i]].get(n) if self.by_group is not None else None
                    v = vals[self.rng.integers(0, len(vals))] if vals else None
                else:
                    raise ValueError(operator)
                if v is not None:
                    F.REGISTRY[n].set(p, v)
            out.append(op._rebuild(p))
        return out


def corrupt_checksums(packets, which=("tcp",), seed=0):
    """Set the chosen checksums to random wrong values and change nothing else (no recomputation)."""
    rng = np.random.default_rng(seed)
    out = []
    for pk in packets:
        raw = bytearray(bytes(pk))
        ihl = (raw[0] & 0x0F) * 4
        spots = []
        if "ip" in which:
            spots.append(10)
        if "tcp" in which and TCP in pk:
            spots.append(ihl + 16)
        for s in spots:
            old = int.from_bytes(raw[s:s + 2], "big")
            new = old
            while new == old:
                new = int(rng.integers(0, 65536))
            raw[s:s + 2] = new.to_bytes(2, "big")
        out.append(IP(bytes(raw)))
    return out
