"""Main-text timestamp table (round 7): balanced accuracy under flow, recording and day splits (ts_v7.py output).
Usage: make_tab_ts_r7.py OUT_TEX TS7_JSON [TS7_JSON ...]"""
import json, sys
import numpy as np
out, files = sys.argv[1], sys.argv[2:]
d = {}
for f in files:
    d.update(json.load(open(f)))
TN = [("iscx_vpn_nonvpn", "ISCX VPN vs.\\ non-VPN"), ("iscx_vpn_apps", "ISCX VPN apps"), ("iscx_nonvpn_apps", "ISCX non-VPN apps"),
      ("iscx2", "ISCX 2-class"), ("ustc_all", "USTC 18-class"), ("vnat_apps", "VNAT apps")]
K = ["presence", "option", "header", "header_option", "header_no_ts", "option@option"]
def rows_of(t, s):
    return [v for k, v in d.items() if k.split("|")[0] == t and k.split("|")[1] == s and k.split("|")[2].isdigit()]
L = [r"\begin{tabular}{llcrcccccc}", r"\toprule",
     r"Task & Split & $k$ & Units & presence & option & header & header + opt. & header w/o ts & option$^{a}$ \\", r"\midrule"]
first = True
for t, tn in TN:
    if f"{t}|meta" not in d:
        continue
    m = d[f"{t}|meta"]; nk = len(m["classes"])
    plan = [("flow", "flow", nk, "")]
    for base, lab in (("recording", "recording"), ("day", "day")):
        cl = d.get(f"{t}|{base}|classes")
        if cl:
            nu = sum(len(m["units"][m["classes"][c]]["recordings" if base == "recording" else "days"]) for c in cl)
            if len(cl) != nk:
                plan.append((f"{base}_flow", "flow", len(cl), ""))
            plan.append((base, lab, len(cl), str(nu)))
    if not first:
        L.append(r"\addlinespace")
    first = False
    seen = set()
    for i, (s, lab, k, nu) in enumerate(plan):
        rs = rows_of(t, s)
        key = (lab, k)
        if not rs or (lab == "flow" and key in seen):
            continue
        seen.add(key)
        vals = []
        for kk in K:
            v = np.array([r[kk] for r in rs if r[kk] == r[kk]], dtype=float)
            vals.append(f"{v.mean():.2f}" if len(v) else "--")
        L.append(f"{tn if i == 0 else ''} & {lab} & {k} & {nu} & " + " & ".join(vals) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
