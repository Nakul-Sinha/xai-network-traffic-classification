"""
Cross-check of the protocol-validity checker against an independent RFC 1071 implementation.

packetdo/validity.py decides checksum validity by comparing the carried checksum with the value the
packet serializer (scapy) recomputes, so PacketDO and the checker share a serializer. This script
removes that dependence: it re-derives every checksum and length verdict straight from the raw
bytes with a from-scratch one's-complement checksum (RFC 1071) and plain header arithmetic, using
no scapy code, and then

  1. compares the two checkers on the E1 population and on every zero-mask and PacketDO
     counterfactual E1 produces (same population size and seed as E1), and
  2. applies 16 adversarial corruptions to valid TCP and UDP packets; both checkers must reject
     every one. Several probes repair the IP header checksum after corrupting the packet, so only
     a length predicate or the pseudo-header-covering L4 checksum can catch them.

  python e1_operator_validity/crosscheck_rfc1071.py [--n 2000] [--seed 0]

Writes results/rfc1071_crosscheck.json and exits nonzero on any disagreement or accepted probe.
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, json, os, sys

from scapy.all import IP, TCP, UDP, Raw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from packetdo import operator as op, validity as vd, fields as F
from packetdo.sampler import PooledSampler
from run_e1 import build_population

RES = os.path.join(HERE, "results")


# ------------------------------------------------------------ independent checker (no scapy)
def ones_complement_sum(data):
    """16-bit one's-complement sum of `data` (RFC 1071), odd length padded with a zero byte."""
    if len(data) % 2:
        data = data + b"\x00"
    s = 0
    for i in range(0, len(data), 2):
        s += (data[i] << 8) | data[i + 1]
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return s


def checksum_holds(data):
    """A region carrying its checksum is intact iff its one's-complement sum is 0xFFFF."""
    return ones_complement_sum(data) == 0xFFFF


def ip_header_checksum(header):
    """Checksum value for an IPv4 header (its checksum field is treated as zero)."""
    h = bytearray(header)
    h[10:12] = b"\x00\x00"
    return (~ones_complement_sum(bytes(h))) & 0xFFFF


def independent_check(raw):
    """Validity predicates of packetdo/validity.py, computed from raw IPv4 bytes only."""
    if len(raw) < 20 or raw[0] >> 4 != 4:
        return {"parses": False, "valid": False}
    ihl = (raw[0] & 0x0F) * 4
    if ihl < 20 or len(raw) < ihl:
        return {"parses": False, "valid": False}
    res = {"parses": True}
    total_len = int.from_bytes(raw[2:4], "big")
    res["ip_len"] = total_len == len(raw)
    res["ip_checksum"] = checksum_holds(raw[:ihl])
    proto = raw[9]
    l4 = raw[ihl:]
    pseudo = raw[12:20] + bytes([0, proto]) + len(l4).to_bytes(2, "big")
    if proto == 6:
        if len(l4) < 20:
            return {"parses": False, "valid": False}
        dataofs = (l4[12] >> 4) * 4
        res["tcp_dataofs"] = 20 <= dataofs <= len(l4)
        res["l4_checksum"] = checksum_holds(pseudo + l4)
    elif proto == 17:
        if len(l4) < 8:
            return {"parses": False, "valid": False}
        res["udp_len"] = int.from_bytes(l4[4:6], "big") == len(l4)
        carried = int.from_bytes(l4[6:8], "big")
        # a carried UDP checksum of 0 means "not computed" and is legal over IPv4 (RFC 768)
        res["l4_checksum"] = carried == 0 or checksum_holds(pseudo + l4)
    res["valid"] = all(res.values())
    return res


# ------------------------------------------------------------ part 1: agreement on E1 cases
def agreement(n, seed):
    pkts = build_population(n, seed)
    sampler = PooledSampler(pkts, seed=seed + 1)
    cases = [("baseline", None, bytes(p)) for p in pkts]
    for field in F.INTERVENABLE:
        for p in pkts:
            if not F.field_present(p, field):
                continue
            cases.append(("zero_mask", field, op.zero_mask_bytes(p, field)))
            donor = sampler.draw(field)
            if donor is not None:
                cases.append(("packet_do", field, op.packet_do_bytes(p, field, donor)))

    counts, disagreements = {}, []
    for kind, field, raw in cases:
        ref = vd.valid(raw)
        ind = independent_check(raw)["valid"]
        c = counts.setdefault(kind, {"n": 0, "valid_scapy": 0, "valid_rfc1071": 0, "agree": 0})
        c["n"] += 1
        c["valid_scapy"] += int(ref)
        c["valid_rfc1071"] += int(ind)
        c["agree"] += int(ref == ind)
        if ref != ind and len(disagreements) < 20:
            disagreements.append({"kind": kind, "field": field, "scapy": ref, "rfc1071": ind,
                                  "raw_hex": raw.hex()})
    total = sum(c["n"] for c in counts.values())
    agree = sum(c["agree"] for c in counts.values())
    return {"n_cases": total, "n_agree": agree, "by_kind": counts,
            "first_disagreements": disagreements}


# ------------------------------------------------------------ part 2: adversarial probes
def _flip(raw, idx, mask=0x01):
    b = bytearray(raw)
    b[idx] ^= mask
    return bytes(b)


def _fix_ip_checksum(raw):
    b = bytearray(raw)
    ihl = (b[0] & 0x0F) * 4
    b[10:12] = ip_header_checksum(bytes(b[:ihl])).to_bytes(2, "big")
    return bytes(b)


def _set16(raw, idx, value, fix_ip=False):
    b = bytearray(raw)
    b[idx:idx + 2] = (value & 0xFFFF).to_bytes(2, "big")
    return _fix_ip_checksum(bytes(b)) if fix_ip else bytes(b)


def probes():
    tcp = bytes(IP(bytes(IP(src="10.1.2.3", dst="192.0.2.80", ttl=64, id=4242) /
                         TCP(sport=40000, dport=443, seq=123456789, window=8192, flags=24) /
                         Raw(b"protocol-valid probe payload"))))
    udp = bytes(IP(bytes(IP(src="10.4.5.6", dst="198.51.100.53", ttl=128, id=777) /
                         UDP(sport=50000, dport=5353) / Raw(b"udp probe payload"))))
    t4, u4 = 20, 20  # L4 offsets (IHL = 5)
    tcp_len = int.from_bytes(tcp[2:4], "big")
    udp_len = int.from_bytes(udp[u4 + 4:u4 + 6], "big")
    return [tcp, udp], [
        ("ip.chksum bit flip (TCP)", _flip(tcp, 11)),
        ("ip.ttl changed, IP checksum stale", _flip(tcp, 8, 0x40)),
        ("ip.src changed, IP checksum stale", _flip(tcp, 12, 0x08)),
        ("ip.len +2, IP checksum repaired", _set16(tcp, 2, tcp_len + 2, fix_ip=True)),
        ("ip.len -1, IP checksum repaired", _set16(tcp, 2, tcp_len - 1, fix_ip=True)),
        ("IHL 5 -> 6, IP checksum stale", _flip(tcp, 0, 0x03)),
        ("ip.dst changed, IP checksum repaired (TCP pseudo-header)",
         _fix_ip_checksum(_flip(tcp, 19, 0x01))),
        ("tcp.chksum bit flip", _flip(tcp, t4 + 17)),
        ("tcp.seq byte changed", _flip(tcp, t4 + 7, 0x10)),
        ("tcp.window changed (non-equivalent value)", _set16(tcp, t4 + 14, 8192 ^ 0x0101)),
        ("tcp.dataofs 5 -> 6", _flip(tcp, t4 + 12, 0x30)),
        ("TCP payload byte changed", _flip(tcp, len(tcp) - 1, 0x20)),
        ("udp.chksum bit flip", _flip(udp, u4 + 7)),
        ("udp.len +1", _set16(udp, u4 + 4, udp_len + 1)),
        ("UDP payload byte changed", _flip(udp, len(udp) - 1, 0x20)),
        ("ip.dst changed, IP checksum repaired (UDP pseudo-header)",
         _fix_ip_checksum(_flip(udp, 19, 0x01))),
    ]


def run_probes():
    bases, cases = probes()
    base_ok = all(vd.valid(b) and independent_check(b)["valid"] for b in bases)
    rows = []
    for name, raw in cases:
        ref = vd.valid(raw)
        ind = independent_check(raw)["valid"]
        rows.append({"probe": name, "accepted_by_scapy_checker": ref,
                     "accepted_by_rfc1071_checker": ind})
    rejected = sum(not r["accepted_by_scapy_checker"] and not r["accepted_by_rfc1071_checker"]
                   for r in rows)
    return {"bases_valid_in_both": base_ok, "n_probes": len(rows), "n_rejected_by_both": rejected,
            "probes": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    agr = agreement(args.n, args.seed)
    prb = run_probes()
    out = {"n_packets": args.n, "seed": args.seed, "agreement": agr, "adversarial": prb}
    os.makedirs(RES, exist_ok=True)
    json.dump(out, open(os.path.join(RES, "rfc1071_crosscheck.json"), "w"), indent=2)

    print(f"agreement: {agr['n_agree']}/{agr['n_cases']} cases")
    for kind, c in agr["by_kind"].items():
        print(f"  {kind:10s} n={c['n']:6d}  valid scapy={c['valid_scapy']:6d}  "
              f"valid rfc1071={c['valid_rfc1071']:6d}  agree={c['agree']}")
    print(f"adversarial probes rejected by both checkers: "
          f"{prb['n_rejected_by_both']}/{prb['n_probes']} (bases valid: {prb['bases_valid_in_both']})")
    for r in prb["probes"]:
        if r["accepted_by_scapy_checker"] or r["accepted_by_rfc1071_checker"]:
            print("  ACCEPTED:", r)
    ok = (agr["n_agree"] == agr["n_cases"] and prb["bases_valid_in_both"]
          and prb["n_rejected_by_both"] == prb["n_probes"])
    print("[OK]" if ok else "[FAIL]")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
