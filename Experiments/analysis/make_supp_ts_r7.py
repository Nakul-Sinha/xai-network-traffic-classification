"""Supplementary section S11 (round 7): the TCP timestamp option under flow, recording and day splits (ts_v7.py).
Usage: make_supp_ts_r7.py OUT_TEX TS7_JSON [TS7_JSON ...]"""
import json, sys
import numpy as np
out, files = sys.argv[1], sys.argv[2:]
d = {}
for f in files:
    d.update(json.load(open(f)))
TN = {"iscx_vpn_nonvpn": "ISCX VPN vs.\\ non-VPN", "iscx2": "ISCX 2-class", "iscx_vpn_apps": "ISCX VPN apps",
      "iscx_nonvpn_apps": "ISCX non-VPN apps", "ustc_all": "USTC 18-class", "vnat_apps": "VNAT apps"}
K = [("presence", "presence"), ("option", "option"), ("header", "header"), ("header_option", "header + opt."), ("header_no_ts", "header w/o ts")]
SPL = [("flow", "flow, all classes"), ("recording_flow", "flow, classes of rec.\\ split"), ("recording", "recording"),
       ("day_flow", "flow, classes of day split"), ("day", "day")]
def rows_of(t, s):
    return [v for k, v in d.items() if k.split("|")[0] == t and k.split("|")[1] == s and k.split("|")[2].isdigit()]
def cell(rs, k, rng):
    v = np.array([r[k] for r in rs if r[k] == r[k]], dtype=float)
    if not len(v):
        return "--"
    return f"{v.mean():.2f}" + (f" ({v.min():.2f}--{v.max():.2f})" if rng and len(v) > 1 else "")
def esc(x):
    return str(x).replace("_", "\\_")
L = [r"\section{Timestamp classifier: flow, recording and day splits}",
     "Random forests (200 trees, depth 12) on the TCP timestamp option and on header fields, IP addresses masked "
     "(\\texttt{realdata\\_v2/ts\\_v7.py}). Inputs: presence of the option; the option (presence, TSval and TSecr); the 18 "
     "parsed header features, which include TSval; the header with presence and TSecr added; and the header without the "
     "timestamp. Each task's sample is drawn like the main loader's: a flow is a bidirectional 5-tuple merged across the "
     "capture files of a class, with at most 1/20 of the class's packets per flow. The capture files of each class are grouped "
     "into \\emph{recordings} (files whose packet time spans overlap, such as the simultaneously recorded a/b pairs of ISCX) and "
     "into recording \\emph{days} (UTC date of the first packet). Flow split: whole flows held out, five seeds. Recording and day "
     "splits: for the classes with at least two recordings (days), half of each class's recordings (days) go to training and the "
     "rest to test; all assignments are scored when there are at most 32, otherwise 32 drawn at random. The same classes are "
     "also scored under the flow split, so that the class set is like for like. Values are balanced accuracy (mean recall over "
     "classes; chance $1/k$), mean over seeds or assignments with the range in parentheses; ``@option'' is the balanced accuracy "
     "of the option model on the test packets that carry the option.\n"]
for t, tn in TN.items():
    if f"{t}|meta" not in d:
        continue
    m = d[f"{t}|meta"]
    L += [f"\\subsection*{{{tn}}}",
          f"{len(m['classes'])} classes, {m['n']:,} packets. Share of packets carrying the option: "
          + ", ".join(f"{esc(c)} {v:.2f}" for c, v in m["option_share_by_class"].items()) + ". Recordings and days per class: "
          + "; ".join(f"{esc(c)}: {len(u['recordings'])} recording{'s' if len(u['recordings']) != 1 else ''}, {len(u['days'])} day{'s' if len(u['days']) != 1 else ''}"
                      for c, u in m["units"].items()) + ".\n",
          r"\begingroup\footnotesize\setlength{\tabcolsep}{2.5pt}", r"\begin{longtable}{lcc" + "c" * (len(K) + 1) + "}", r"\toprule",
          "Split & classes & runs & " + " & ".join(n for _, n in K) + r" & @option \\", r"\midrule"]
    for s, sn in SPL:
        rs = rows_of(t, s)
        if not rs:
            continue
        base = s.replace("_flow", "")
        cl = d.get(f"{t}|{base}|classes")
        ncl = len(cl) if cl and s != "flow" else len(m["classes"])
        L.append(f"{sn} & {ncl} & {len(rs)} & " + " & ".join(cell(rs, k, s in ('recording', 'day')) for k, _ in K)
                 + f" & {cell(rs, 'option@option', s in ('recording', 'day'))} \\\\")
    L += [r"\bottomrule", r"\end{longtable}", r"\endgroup"]
    for base in ("recording", "day"):
        cl = d.get(f"{t}|{base}|classes")
        if cl:
            rs = rows_of(t, base)
            nb = sum(r["option"] < r["header_no_ts"] for r in rs); nh = sum(r["option"] < r["header"] for r in rs)
            L.append(f"{base.capitalize()} split: classes " + ", ".join(esc(m["classes"][c]) for c in cl)
                     + f"; the option is below the header without the timestamp in {nb} and below the header in {nh} of {len(rs)} assignments.\n")
        elif any(k.startswith(f"{t}|meta") for k in d):
            pass
open(out, "w").write("\n".join(L) + "\n")
print(out, len(L))
