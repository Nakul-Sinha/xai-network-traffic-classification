"""Summarize ts_v7.py output: flow, recording and day splits, with the like-for-like flow split on the same classes.
Usage: python analysis/r7_ts_summary.py TS7_JSON OUT_PREFIX"""
import json, sys
import numpy as np
K = ("presence", "option", "header", "header_option", "header_no_ts")
d = json.load(open(sys.argv[1])); out = sys.argv[2]
tasks = sorted({k.split("|")[0] for k in d})
S, lines = {}, []
for t in tasks:
    meta = d.get(f"{t}|meta", {})
    for split in ("flow", "recording", "recording_flow", "day", "day_flow"):
        rs = [v for k, v in d.items() if k.split("|")[0] == t and k.split("|")[1] == split and k.split("|")[2].isdigit()]
        if not rs:
            continue
        row = {"n": len(rs), "chance": float(np.mean([r["chance"] for r in rs])),
               "majority": float(np.mean([r["majority"] for r in rs]))}
        for k in K:
            for suf in ("", "_acc", "@option"):
                v = [r[k + suf] for r in rs if r[k + suf] == r[k + suf]]
                row[k + suf] = [float(np.mean(v)), float(min(v)), float(max(v))] if v else None
        row["option_below_header_no_ts"] = int(sum(r["option"] < r["header_no_ts"] for r in rs))
        row["option_below_header"] = int(sum(r["option"] < r["header"] for r in rs))
        if split in ("recording", "day"):
            row["classes"] = [meta.get("classes", [])[c] for c in d.get(f"{t}|{split}|classes", [])]
        S[f"{t}|{split}"] = row
        f = lambda k: f"{row[k][0]:.3f} ({row[k][1]:.2f}-{row[k][2]:.2f})" if row[k] else "-"
        lines.append(f"{t:18s} {split:15s} n={row['n']:2d} chance={row['chance']:.2f} | option {f('option')} | header {f('header')} | "
                     f"hdr+opt {f('header_option')} | hdr w/o ts {f('header_no_ts')} | presence {f('presence')} | option@opt {f('option@option')} | "
                     f"opt<hdr_no_ts {row['option_below_header_no_ts']}/{row['n']} opt<hdr {row['option_below_header']}/{row['n']}"
                     + (f" | classes {row.get('classes')}" if row.get('classes') else ""))
json.dump(S, open(out + ".json", "w"), indent=1)
open(out + ".md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
