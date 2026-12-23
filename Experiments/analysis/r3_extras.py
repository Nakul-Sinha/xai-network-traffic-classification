"""Round-3 side analyses for the response and the supplementary.

1. label changes between the matched checksum-control rule and the single-floor (legacy) rule
2. how often explainers give importance to masked (invisible) fields (legacy scoring keeps them)
3. necessity per actual change for fields the intervention rarely changes
4. flows per class and training packet share per class under the round-3 split (finding 6)
usage: python r3_extras.py RESULTS_DIR OUT_PREFIX
"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np

d, outp = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(d, "real_v3_*.json")))
rel = defaultdict(lambda: {"changed": 0, "total": 0, "to_used": 0, "to_unused": 0, "by_field": defaultdict(int)})
masked = defaultdict(lambda: [0, 0])
perchange = defaultdict(list)
splits = {}
for f in files:
    r = json.load(open(f))
    task, mask = r["task"], r["mask"]
    for fam in ("cnn", "rf", "xgb"):
        if fam not in r:
            continue
        gt = r[fam]["gt"]
        cand = gt.get("candidates", gt["fields"])
        new, old = gt["labels"], gt.get("labels_legacy", {})
        k = f"{task}|{mask}|{fam}"
        for fld in cand:
            if fld not in old:
                continue
            u_new, u_old = new[fld] != "unused", old[fld] != "unused"
            rel[k]["total"] += 1
            if u_new != u_old:
                rel[k]["changed"] += 1
                rel[k]["to_used" if u_new else "to_unused"] += 1
                rel[k]["by_field"][fld] += 1
        if mask == "ip":
            for ex, a in r[fam].get("audit_legacy", {}).items():
                m = masked[f"{fam}|{ex}"]
                m[0] += int(any(x in ("ip.src", "ip.dst") for x in a.get("named", [])))
                m[1] += 1
        for fld in cand:
            s = gt["summary"][fld]
            cr = s.get("change_rate", 1.0)
            if 0 < cr < 0.5:
                perchange[f"{task}|{fam}|{fld}"].append((cr, s.get("excess", s["Nout"]), s.get("excess", s["Nout"]) / cr,
                                                        new[fld]))
    if mask == "ip" and r["seed"] == 0:
        splits[task] = {"classes": r["classes"], "split": r["split"],
                        "data": {c: {k: v for k, v in s.items() if k != "files"} for c, s in r["data"].items()}}

res = {"relabel": {k: dict(v, by_field=dict(v["by_field"])) for k, v in rel.items()},
       "masked_named": {k: {"runs_naming_masked": a, "runs": b} for k, (a, b) in masked.items()},
       "per_change": {k: [{"change_rate": a, "excess": b, "excess_per_change": c, "label": l} for a, b, c, l in v]
                      for k, v in perchange.items()},
       "splits": splits}
json.dump(res, open(outp + ".json", "w"), indent=1)

L = ["# Round-3 side analyses", "", "## Labels moved by the matched control (candidates only)", "",
     "| task | mask | model | changed / total | to used | to unused | fields |", "|---|---|---|---|---|---|---|"]
for k, v in sorted(rel.items()):
    t, m, fam = k.split("|")
    L.append(f"| {t} | {m} | {fam} | {v['changed']}/{v['total']} | {v['to_used']} | {v['to_unused']} | "
             + ", ".join(f"{a} ({b})" for a, b in sorted(v["by_field"].items(), key=lambda x: -x[1])) + " |")
tot = sum(v["changed"] for v in rel.values()); n = sum(v["total"] for v in rel.values())
L += ["", f"Overall: {tot}/{n} candidate labels change ({100 * tot / max(n, 1):.1f}%).", "",
      "## Runs in which an explainer names a masked address (legacy scoring)", "",
      "| model | explainer | runs |", "|---|---|---|"]
for k, (a, b) in sorted(masked.items()):
    fam, ex = k.split("|")
    L.append(f"| {fam} | {ex} | {a}/{b} |")
L += ["", "## Fields changed in fewer than half of the packets: excess per actual change", "",
      "| task | model | field | change rate | excess | excess per change | labels |", "|---|---|---|---|---|---|---|"]
for k, v in sorted(perchange.items()):
    t, fam, fld = k.split("|")
    a = np.array([x[:3] for x in v])
    labs = ",".join(sorted(set(x[3][0] for x in v)))
    L.append(f"| {t} | {fam} | {fld} | {a[:, 0].mean():.2f} | {a[:, 1].mean():.4f} | {a[:, 2].mean():.4f} | {labs} |")
L += ["", "## Round-3 split, seed 0 (flows per class, training share of packets)", ""]
for t, s in splits.items():
    L.append(f"- {t}: " + "; ".join(f"{s['classes'][int(c)] if c.isdigit() and int(c) < len(s['classes']) else c}: "
                                     f"{v['flows']} flows, {v['train_flows']} train, share {v['train_share']:.2f}"
                                     for c, v in s["split"].items()))
open(outp + ".md", "w").write("\n".join(L) + "\n")
print(f"{len(files)} files -> {outp}.json/.md")
