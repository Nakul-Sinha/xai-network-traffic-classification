"""
Per-packet byte-to-field map and model inputs for real packets.

Version 1 (benchmark/explainers.py BYTE_FIELD_OFFSETS) assumed a 20-byte IP header and a 20-byte
TCP header for every packet, so on ISCX packets (12 bytes of TCP options) option bytes, including
the timestamp, were scored as payload, and checksum bytes were left out of the audit. Here every
packet gets its own map from its IHL and data offset, and every byte of the model window belongs to
exactly one region.

Regions fall in three groups:
  intervenable  fields PacketDO resamples (the audit's candidate set)
  dependent     fields PacketDO recomputes (lengths, checksums, offsets); explainers may still credit them
  other         remaining header bytes (version/IHL, urgent pointer, other TCP options, window padding)
"""
import numpy as np

INTERVENABLE = ["ip.tos", "ip.id", "ip.flags", "ip.ttl", "ip.src", "ip.dst",
                "tcp.sport", "tcp.dport", "tcp.seq", "tcp.ack", "tcp.flags", "tcp.window",
                "tcp.ts", "payload"]
DEPENDENT = ["ip.len", "ip.chksum", "ip.proto", "tcp.dataofs", "tcp.chksum"]
OTHER = ["ip.vihl", "ip.opts", "tcp.urgptr", "tcp.opts", "pad"]
REGIONS = INTERVENABLE + DEPENDENT + OTHER
RID = {r: i for i, r in enumerate(REGIONS)}

MASKS = {"none": [], "ip": ["ip.src", "ip.dst"]}


def region_map(ip, win):
    """Array of length `win`: region index of each byte of the first `win` bytes of an IPv4/TCP packet."""
    lab = np.full(win, RID["pad"], dtype=np.int16)

    def put(a, b, name):
        a, b = max(a, 0), min(b, win)
        if a < b:
            lab[a:b] = RID[name]

    ihl = (ip[0] & 0x0F) * 4
    put(0, 1, "ip.vihl"); put(1, 2, "ip.tos"); put(2, 4, "ip.len"); put(4, 6, "ip.id")
    put(6, 8, "ip.flags"); put(8, 9, "ip.ttl"); put(9, 10, "ip.proto"); put(10, 12, "ip.chksum")
    put(12, 16, "ip.src"); put(16, 20, "ip.dst"); put(20, ihl, "ip.opts")
    t = ihl
    dofs = (ip[t + 12] >> 4) * 4
    put(t, t + 2, "tcp.sport"); put(t + 2, t + 4, "tcp.dport"); put(t + 4, t + 8, "tcp.seq")
    put(t + 8, t + 12, "tcp.ack"); put(t + 12, t + 13, "tcp.dataofs"); put(t + 13, t + 14, "tcp.flags")
    put(t + 14, t + 16, "tcp.window"); put(t + 16, t + 18, "tcp.chksum"); put(t + 18, t + 20, "tcp.urgptr")
    put(t + 20, t + dofs, "tcp.opts")
    i, end = t + 20, t + dofs
    while i < end and i < len(ip):  # locate TSval inside the options
        kind = ip[i]
        if kind == 0:
            break
        if kind == 1:
            i += 1
            continue
        if i + 1 >= len(ip):
            break
        olen = ip[i + 1]
        if kind == 8 and olen == 10:
            put(i + 2, i + 6, "tcp.ts")
        i += max(olen, 2)
    put(t + dofs, len(ip), "payload")
    return lab


def window(ip, win, mask="ip"):
    """Model input: first `win` bytes scaled to [0, 1], zero-padded, with the masked regions zeroed."""
    b = np.zeros(win, dtype=np.float32)
    raw = np.frombuffer(ip[:win], dtype=np.uint8)
    b[:len(raw)] = raw / 255.0
    if MASKS[mask]:
        lab = region_map(ip, win)
        for r in MASKS[mask]:
            b[lab == RID[r]] = 0.0
    return b


def windows(raws, win, mask="ip"):
    return np.stack([window(r, win, mask) for r in raws])


AGGREGATIONS = ("mean", "sum", "max", "l2", "signed_sum")


def regions_to_fields(byte_attr, maps, fields, agg="mean"):
    """(n, win) byte attributions + (n, win) region maps -> (n, len(fields)) field scores.

    agg="mean" follows the version-1 convention (mean |attr| over the field's bytes); "sum" is the L1
    norm of the field's byte scores, "max" the largest |attr|, "l2" the Euclidean norm and
    "signed_sum" the absolute value of the signed sum (the field's share of the output for methods
    whose byte scores add up to the output change). A field absent from a packet (no timestamp
    option, no payload in the window) scores 0 for that packet.
    """
    b = np.asarray(byte_attr, dtype=np.float64)
    a = np.abs(b)
    out = np.zeros((a.shape[0], len(fields)))
    for j, f in enumerate(fields):
        m = maps == RID[f]
        if agg == "mean":
            out[:, j] = (a * m).sum(1) / np.maximum(m.sum(1), 1)
        elif agg == "sum":
            out[:, j] = (a * m).sum(1)
        elif agg == "max":
            out[:, j] = (a * m).max(1)
        elif agg == "l2":
            out[:, j] = np.sqrt(((a * m) ** 2).sum(1))
        elif agg == "signed_sum":
            out[:, j] = np.abs((b * m).sum(1))
        else:
            raise ValueError(agg)
    return out


# ------------------------- parsed header features (tree models) -------------------------
def _u(b):
    return int.from_bytes(b, "big")


FEATURES = ["ip.tos", "ip.id", "ip.flags", "ip.ttl", "ip.src", "ip.dst", "tcp.sport", "tcp.dport",
            "tcp.seq", "tcp.ack", "tcp.flags", "tcp.window", "tcp.ts", "payload_len",
            "payload_b0", "payload_b1", "payload_b2", "payload_b3"]
FEATURE_TO_FIELD = {"payload_len": "payload", "payload_b0": "payload", "payload_b1": "payload",
                    "payload_b2": "payload", "payload_b3": "payload"}


def features(ip, mask="ip"):
    ihl = (ip[0] & 0x0F) * 4
    t = ihl
    dofs = (ip[t + 12] >> 4) * 4
    lab = region_map(ip, len(ip))
    ts = np.where(lab == RID["tcp.ts"])[0]
    pl = ip[t + dofs:]
    v = [ip[1], _u(ip[4:6]), ip[6] >> 5, ip[8], _u(ip[12:16]), _u(ip[16:20]),
         _u(ip[t:t + 2]), _u(ip[t + 2:t + 4]), _u(ip[t + 4:t + 8]), _u(ip[t + 8:t + 12]),
         ip[t + 13], _u(ip[t + 14:t + 16]), _u(ip[ts[0]:ts[0] + 4]) if len(ts) else -1, len(pl)]
    v += [pl[k] if len(pl) > k else -1 for k in range(4)]
    v = np.array(v, dtype=np.float64)
    for r in MASKS[mask]:
        v[FEATURES.index(r)] = 0.0
    return v


def feature_matrix(raws, mask="ip"):
    return np.stack([features(r, mask) for r in raws])


def features_to_fields(sv, fields):
    out = np.zeros((sv.shape[0], len(fields)))
    for i, nm in enumerate(FEATURES):
        f = FEATURE_TO_FIELD.get(nm, nm)
        if f in fields:
            out[:, fields.index(f)] += np.abs(sv[:, i])
    return out
