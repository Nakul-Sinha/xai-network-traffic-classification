"""Round-3 YaTC sensitivity: relabel with other necessity rules (k*SE, relative cut) and rescore the stored
field attributions; also the rank of the max-excess field. Usage (from /home/user/v2/Experiments):
python sens_yatc_v3.py RESULTS_DIR/yatc OUT_PREFIX"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.getcwd())
from benchmark import groundtruth_v2 as GT2
from benchmark import explainers_v2 as EX2

d, out = sys.argv[1], sys.argv[2]
res = defaultdict(lambda: defaultdict(list)); nused = defaultdict(lambda: defaultdict(list)); top = defaultdict(list)
for f in sorted(glob.glob(os.path.join(d, "yatc_v3_*_ip_seed*.json"))):
    r = json.load(open(f)); task = r["task"]; z = np.load(f[:-5] + ".npz"); g = r["yatc"]["gt"]
    vis = [x for x in g["fields"] if x not in set(g["invisible"] or [])]
    attrs = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("attr::")}
    for k in (3.0,):
        for rel in (0.0, 0.01, 0.02, 0.05, 0.10):
            lab, cut = GT2.label_fields_matched(g["summary"], g["pairs"], g["R_sets"], vis, k_se=k, min_rel=rel)
            cand = cut["candidates"]; s = f"k{k:g}_rel{rel:g}"
            gt = {"fields": g["fields"], "labels": lab, "candidates": cand, "summary": g["summary"]}
            nused[s][task].append((sum(lab[c] != "unused" for c in cand), len(cand)))
            for ex, A in attrs.items():
                a = EX2.audit_v3(A, gt, named_frac=0.2)
                res[(s, ex)][task].append((a["fc"], a["recall"], a.get("auroc", np.nan), a["chance"]))
    cand = g["candidates"]; best = max(cand, key=lambda c: g["summary"][c]["excess"])
    for ex, A in attrs.items():
        gl = np.abs(np.atleast_2d(A)).mean(0)
        order = sorted(cand, key=lambda c: -gl[g["fields"].index(c)])
        top[ex].append(order.index(best) + 1)
tm = lambda bt, i: float(np.mean([np.nanmean([v[i] for v in vs]) for vs in bt.values()]))
S, L = {}, ["# YaTC sensitivity (4 tasks x 3 seeds, IP masked; mean of task means)", "", "| rule | used/cand | chance | " +
            " | ".join(sorted(attrs)) + " (FC/recall/AUROC) |", "|---" * (3 + len(attrs)) + "|"]
for s in sorted(nused):
    bt = nused[s]; u = np.mean([np.mean([a for a, b in v]) for v in bt.values()]); c = np.mean([np.mean([b for a, b in v]) for v in bt.values()])
    ch = tm(res[(s, "Saliency")], 3); row = []
    for ex in sorted(attrs):
        fc, rc, au = (tm(res[(s, ex)], i) for i in range(3)); row.append(f"{fc:.2f}/{rc:.2f}/{au:.2f}")
        S[f"{s}|{ex}"] = dict(fc=fc, recall=rc, auroc=au)
    S[f"{s}|used"] = [float(u), float(c)]; S[f"{s}|chance"] = ch
    L.append(f"| {s} | {u:.1f}/{c:.1f} | {ch:.2f} | " + " | ".join(row) + " |")
L += ["", "| explainer | max-excess field ranked 1st | within top 2 | mean rank |", "|---|---|---|---|"]
for ex, v in sorted(top.items()):
    v = np.array(v); L.append(f"| {ex} | {np.mean(v == 1):.2f} | {np.mean(v <= 2):.2f} | {v.mean():.1f} |")
    S[f"top|{ex}"] = dict(first=float(np.mean(v == 1)), top2=float(np.mean(v <= 2)), mean=float(v.mean()))
open(out + ".md", "w").write("\n".join(L) + "\n"); json.dump(S, open(out + ".json", "w"), indent=1); print("\n".join(L))
