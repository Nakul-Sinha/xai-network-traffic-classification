"""Oracle explainer (importance = reference excess) for the synthetic, ET-BERT and YaTC runs: its recall at the
paper's naming cut (20% of the maximum) is the ceiling that the cut allows. Usage: python -I oracle_other_v4.py RESULTS_DIR OUT_JSON"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
R, out = sys.argv[1], sys.argv[2]

def oracle(g, cut=0.2):
    cand = g.get("candidates") or [x for x in g["summary"] if g["summary"][x].get("change_rate", 1) >= 0.01]
    E = np.array([max(g["summary"][x].get("excess", g["summary"][x]["Nout"]), 0.0) for x in cand])
    used = np.array([g["labels"][x] != "unused" for x in cand])
    named = E >= cut * E.max() if E.max() > 0 else np.zeros(len(E), bool)
    return {"recall": float((named & used).sum() / used.sum()) if used.any() else np.nan,
            "fc": float((named & ~used).sum() / max(named.sum(), 1)), "n_used": int(used.sum()), "n_cand": len(cand)}

res = defaultdict(list)
for f in sorted(glob.glob(os.path.join(R, "synthetic", "*.json"))):
    r = json.load(open(f))
    if "cnn" not in r or "gt" not in r["cnn"]:
        continue
    res[f"synth|{r['data']}|{r['p']}"].append(oracle(r["cnn"]["gt"]))
for f in sorted(glob.glob(os.path.join(R, "etbert", "etbert_v*_*.json"))):
    r = json.load(open(f)); res[f"etbert|{r['task']}|{r['variant']}"].append(oracle(r["etbert"]["gt"]))
for f in sorted(glob.glob(os.path.join(R, "yatc", "yatc_v*_*.json"))):
    r = json.load(open(f)); res[f"yatc|{r['task']}"].append(oracle(r["yatc"]["gt"]))
S = {k: {m: float(np.nanmean([x[m] for x in v])) for m in ("recall", "fc", "n_used", "n_cand")} | {"runs": len(v)} for k, v in res.items()}
json.dump(S, open(out, "w"), indent=1)
for k, v in sorted(S.items()):
    print(k, v)
