"""Supplementary section S11 (round 8): the TCP timestamp option under flow, recording and day splits (ts_v7.py),
and the recording split by the time between recordings (ts_gap_r8.py).
Usage: make_supp_ts_r8.py OUT_TEX TS7_JSON [TS7_JSON ...] --gap GAP_JSON [GAP_JSON ...]"""
import json, sys
import numpy as np
args = sys.argv[1:]
out = args[0]
cut = args.index("--gap") if "--gap" in args else len(args)
files, gaps = args[1:cut], args[cut + 1:]
d = {}
for f in files:
    d.update(json.load(open(f)))
G = {}
for f in gaps:
    G.update(json.load(open(f)))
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
     "of the option model on the test packets that carry the option. The ISCX captures were read from the first 600~MB of each "
     "capture file, which shortens a few long non-VPN captures: the non-VPN application task has 20,667 packets here against "
     "20,700 in the main runs. USTC recordings cannot be told apart: 18 of its 22 capture files start in January 1970 (their "
     "clocks were not set), so the files of a class overlap in time and every class forms one recording.\n"]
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
if G:
    KG = (("option", "option"), ("header", "header"), ("header_no_ts", "header w/o ts"))
    L += [r"\subsection*{Recording split by the time between recordings}",
          "The recording split above, repeated with the same sample, recordings, assignments and forest "
          "(\\texttt{realdata\\_v2/ts\\_gap\\_r8.py}; the balanced accuracies equal those above). For every assignment and every "
          "held-out recording with at least 20 test packets that carry the option, the gap is the time between the recording and "
          "the nearest training recording of its class (zero when their spans overlap). Values are recall on the recording's "
          "option packets, averaged over (assignment, recording) rows within each gap bin.\n",
          r"\begingroup\footnotesize\setlength{\tabcolsep}{3pt}", r"\begin{longtable}{llccl" + "c" * len(KG) + "}", r"\toprule",
          "Task & gap & recordings & rows & classes & " + " & ".join(n for _, n in KG) + r" \\", r"\midrule"]
    for t, tn in TN.items():
        g = G.get(t)
        if not g or not g.get("bins"):
            continue
        for lab, b in g["bins"].items():
            L.append(f"{tn} & {lab} & {b['recordings']} & {b['rows']} & {', '.join(esc(c) for c in b['classes'])} & "
                     + " & ".join(f"{b[k + '@option']:.2f}" for k, _ in KG) + r" \\")
    L += [r"\bottomrule", r"\end{longtable}", r"\endgroup"]
    for t, tn in TN.items():
        g = G.get(t)
        if g and g.get("per_class"):
            L.append(f"{tn}, per class (median gap in hours; option / header / header w/o ts on option packets): "
                     + "; ".join(f"{esc(c)} {v['gap_h_median']:.1f} h, {v['option@option']:.2f} / {v['header@option']:.2f} / {v['header_no_ts@option']:.2f}"
                                 for c, v in g["per_class"].items()) + ".\n")
open(out, "w").write("\n".join(L) + "\n")
print(out, len(L))
