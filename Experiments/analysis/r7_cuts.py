"""Round 7: the comparison with the length-only explainer at four necessity cuts.

used = excess > 3 SE and excess > cut x largest excess, for cut in 2, 5 (the paper), 10 and 20%. For each cut:
mean number of used candidates, the length-only explainer's AUROC, and for each byte explainer and pooling
rule (mean, sum, absolute signed sum) the pooled AUROC, the pooled margin over length and the number of
tasks (of seven) on which the task-mean AUROC exceeds that of length. Pooled = mean of source means.

Usage (from the Experiments folder):
  python analysis/r7_cuts.py OUT_PREFIX 'GLOB_OF_MASKED_REAL_V5_JSON'
"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), "analysis"))
from realdata_v2 import fieldmap as FM
from derive_rule_root import cnn_attrs
from r6_length import pooled

CUTS = (0.02, 0.05, 0.10, 0.20)
RULES = ("mean", "sum", "signed_sum")
EXS = ("IG, data baseline", "DeepSHAP", "KernelSHAP", "LIME", "Occlusion (zero field)", "Saliency", "SmoothGrad",
       "Grad x Input", "IntegratedGradients")


def main():
    out, pat = sys.argv[1], sys.argv[2]
    V = defaultdict(lambda: defaultdict(list))   # (cut, who, rule) -> task -> [auroc per run]
    N = defaultdict(lambda: defaultdict(list))   # cut -> task -> [n_used]
    undefined = defaultdict(int)
    for f in sorted(glob.glob(pat)):
        r = json.load(open(f)); task = r["task"]; z = np.load(f[:-5] + ".npz")
        g = r["cnn"]["gt"]; fields = g["fields"]; cand = g["candidates"]; ci = [fields.index(c) for c in cand]
        S = g["summary"]; E = np.array([S[c]["excess"] for c in cand]); SE = np.array([S[c].get("excess_se", 0) for c in cand])
        maps = z["maps_gt"]
        L = np.stack([(maps == FM.RID[x]).sum(1) for x in fields], 1).astype(float).mean(0)[ci]
        att = {ru: cnn_attrs(z, fields, ru) for ru in RULES}
        for c in CUTS:
            used = (E > 3 * SE) & (E > c * E.max())
            N[c][task].append(float(used.sum()))
            if not 0 < used.sum() < len(used):
                undefined[c] += 1
                continue
            V[(c, "length", "-")][task].append(roc_auc_score(used, L))
            for ru in RULES:
                for ex, A in att[ru].items():
                    if ex in EXS:
                        V[(c, ex, ru)][task].append(roc_auc_score(used, np.atleast_2d(A).mean(0)[ci]))
    res = {}
    lines = ["# Length-only comparison at four necessity cuts (masked byte CNN, 7 tasks, 4 sources)", ""]
    for c in CUTS:
        T = {k[1:]: {t: float(np.mean(v)) for t, v in d.items()} for k, d in V.items() if k[0] == c}
        Ln = T[("length", "-")]
        row = {"cut": c, "n_used": pooled({t: float(np.mean(v)) for t, v in N[c].items()}),
               "undefined_runs": undefined[c], "length_auroc": pooled(Ln), "explainers": {}}
        for (ex, ru), d in T.items():
            if ex == "length":
                continue
            row["explainers"][f"{ex}|{ru}"] = {"auroc": pooled(d), "margin": pooled(d) - pooled(Ln),
                                               "beats": int(sum(d[t] > Ln[t] for t in d if t in Ln)),
                                               "per_task_margin": {t: d[t] - Ln[t] for t in d if t in Ln}}
        res[str(c)] = row
        lines.append(f"## cut {int(c * 100)}%: used {row['n_used']:.2f}, undefined runs {undefined[c]}, length AUROC {row['length_auroc']:.3f}")
        for ex in EXS:
            cells = []
            for ru in RULES:
                e = row["explainers"].get(f"{ex}|{ru}")
                cells.append(f"{ru} {e['auroc']:.2f} ({e['margin']:+.2f}, {e['beats']}/7)" if e else f"{ru} -")
            lines.append(f"- {ex}: " + "; ".join(cells))
        lines.append("")
    json.dump(res, open(out + ".json", "w"), indent=1)
    open(out + ".md", "w").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
