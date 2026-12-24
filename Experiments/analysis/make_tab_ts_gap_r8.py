"""Round 8: main-text table of the recording split by time gap (ts_gap_r8.py outputs).
Usage: make_tab_ts_gap_r8.py OUT GAP_JSON [GAP_JSON ...]"""
import json, sys
out, files = sys.argv[1], sys.argv[2:]
G = {}
for f in files:
    G.update(json.load(open(f)))
TN = {"iscx_vpn_apps": "ISCX VPN apps", "iscx_nonvpn_apps": "ISCX non-VPN apps", "vnat_apps": "VNAT apps"}
L = [r"\begin{tabular}{@{}llccccc@{}}", r"\toprule",
     r"Task & gap to training recording & recordings (rows) & classes & option & header & header w/o ts \\", r"\midrule"]
first = True
for t, tn in TN.items():
    g = G.get(t)
    if not g:
        continue
    if not first:
        L.append(r"\addlinespace[2pt]")
    first = False
    for i, (lab, b) in enumerate(g["bins"].items()):
        L.append(f"{tn if i == 0 else ''} & {lab} & {b['recordings']} ({b['rows']}) & {len(b['classes'])} & "
                 f"{b['option@option']:.2f} & {b['header@option']:.2f} & {b['header_no_ts@option']:.2f} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
