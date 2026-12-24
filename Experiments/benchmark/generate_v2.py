"""
Synthetic generator variants for Phase 3 of the revision (generate.py is left unchanged).

  xor     two classes; the label is carried by the INTERACTION of two planted fields:
          (ip.ttl == 128) XOR (tcp.window == 65535) equals the class with probability p, and each
          field alone is uninformative. Tests whether explainers credit both halves of an interaction
          and whether single-field necessity sees them.
  4class  four classes, payload-length means 100/140/180/220 bytes, ip.ttl in {32, 64, 128, 255} and
          tcp.window in {4096, 8192, 32768, 65535} each carry the class with probability p (else a
          uniformly random class value). The multi-class version of the original benchmark.

Usage: python benchmark/generate_v2.py --mode xor --p 1.0 --out benchmark/data/xor_p10.npz
"""
import argparse, os, pickle
import numpy as np
from scapy.all import IP, TCP, Raw
from benchmark.generate import pkt_to_bytes, WIN

TTL4 = [32, 64, 128, 255]
WIN4 = [4096, 8192, 32768, 65535]


def _packet(rng, plen, ttl, win):
    pkt = IP(src=f"10.{rng.integers(0,256)}.{rng.integers(0,256)}.{rng.integers(1,255)}",
             dst=f"192.168.{rng.integers(0,256)}.{rng.integers(1,255)}",
             ttl=int(ttl), id=int(rng.integers(0, 65536))) / \
          TCP(sport=int(rng.integers(1024, 65535)), dport=443, window=int(win),
              seq=int(rng.integers(0, 2**32 - 1)), flags=int(rng.choice([2, 16, 24]))) / \
          Raw(bytes(rng.integers(0, 256, plen, dtype=np.uint8)))
    return IP(bytes(pkt))


def make_xor(cls, p, rng):
    plen = max(8, min(int(rng.normal(120 if cls == 0 else 170, 45)), 300))
    a = int(rng.integers(0, 2))
    b = a ^ cls if rng.random() < p else int(rng.integers(0, 2))
    return _packet(rng, plen, [64, 128][a], [8192, 65535][b])


def make_4class(cls, p, rng):
    plen = max(8, min(int(rng.normal([100, 140, 180, 220][cls], 45)), 340))
    ttl = TTL4[cls] if rng.random() < p else TTL4[int(rng.integers(0, 4))]
    win = WIN4[cls] if rng.random() < p else WIN4[int(rng.integers(0, 4))]
    return _packet(rng, plen, ttl, win)


def build(mode, n, p, seed):
    rng = np.random.default_rng(seed)
    k = 2 if mode == "xor" else 4
    pkts, X, y = [], [], []
    for i in range(n):
        c = i % k
        pk = make_xor(c, p, rng) if mode == "xor" else make_4class(c, p, rng)
        pkts.append(pk); X.append(pkt_to_bytes(pk)); y.append(c)
    return pkts, np.stack(X), np.array(y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["xor", "4class"], required=True)
    ap.add_argument("--p", type=float, required=True)
    ap.add_argument("--n", type=int, default=6000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    pkts, X, y = build(a.mode, a.n, a.p, a.seed)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    np.savez_compressed(a.out, X=X, y=y, p=a.p, seed=a.seed, mode=a.mode, win=WIN)
    pickle.dump([bytes(pk) for pk in pkts], open(a.out.replace(".npz", "_pkts.pkl"), "wb"))
    print(f"{a.mode} p={a.p} n={a.n} classes={len(set(y.tolist()))} -> {a.out}")


if __name__ == "__main__":
    main()
