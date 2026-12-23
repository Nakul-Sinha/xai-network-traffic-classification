"""Round 6: the length-only explainer as a baseline for the masked byte CNN.

The length-only explainer gives every byte the same score and sums the scores within a field, so a field's
score is its number of bytes in the packet's window (zero where the field is absent), averaged over packets.
It knows nothing about the model. For each task this script reports its false confidence, recall and AUROC
under the paper's audit (naming cut 20%), and, for every byte explainer and pooling rule, the AUROC margin
over it and the number of tasks on which the explainer beats it. It also counts the equal-length
(used, unused) candidate pairs per run.

Usage (from the Experiments folder):
  python analysis/r6_length.py OUT_PREFIX 'GLOB_OF_MASKED_REAL_V5_JSON'
"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), "analysis"))
from benchmark import explainers_v2 as EX2
from realdata_v2 import fieldmap as FM
from derive_rule_root import cnn_attrs
from r5_analysis import extra_scores, RULES

SOURCE = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN", "ustc2": "USTC",
          "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT"}
TASKS = list(SOURCE)


def pooled(d):
    """Mean of source means of a {task: value} dict."""
    by = defaultdict(list)
    for t, v in d.items():
        if v == v:
            by[SOURCE[t]].append(v)
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")


def main():
    out, pat = sys.argv[1], sys.argv[2]
    S = defaultdict(lambda: defaultdict(list))  # (who, rule, metric) -> task -> values
    pairs = defaultdict(list)
    for f in sorted(glob.glob(pat)):
        r = json.load(open(f))
        task = r["task"]
        z = np.load(f[:-5] + ".npz")
        g = r["cnn"]["gt"]; fields = g["fields"]
        gt = {"fields": fields, "labels": g["labels"], "candidates": g["candidates"], "summary": g["summary"]}
        maps = z["maps_gt"]
        L = np.stack([(maps == FM.RID[x]).sum(1) for x in fields], 1).astype(float)
        au = EX2.audit_v3(L, gt)
        for m in ("fc", "recall", "auroc", "chance"):
            S[("length", "-", m)][task].append(au[m])
        lengths = np.array([L[L[:, j] > 0, j].mean() if (L[:, j] > 0).any() else 0.0 for j in range(len(fields))])
        for rule in RULES:
            for ex, A in cnn_attrs(z, fields, rule).items():
                a = EX2.audit_v3(A, gt)
                for m in ("fc", "auroc"):
                    S[(ex, rule, m)][task].append(a[m])
                if rule == "mean":
                    e = extra_scores(A, gt, lengths)
                    if ex == "Saliency":
                        pairs[task].append(e["n_pairs_eq"])
    res = {"|".join(k): {t: float(np.nanmean(v)) for t, v in d.items()} for k, d in S.items()}
    len_auc = res["length|-|auroc"]
    chance = res["length|-|chance"]
    summary = {"length": {m: pooled(res[f"length|-|{m}"]) for m in ("fc", "recall", "auroc", "chance")},
               "length_below_chance": int(sum(res["length|-|fc"][t] < chance[t] for t in TASKS if t in chance)),
               "pairs": {"total": int(sum(sum(v) for v in pairs.values())), "min": int(min(min(v) for v in pairs.values())),
                         "max": int(max(max(v) for v in pairs.values())), "per_task": {t: v for t, v in pairs.items()}},
               "margin": {}}
    for k in res:
        ex, rule, m = k.split("|")
        if ex == "length" or m != "auroc":
            continue
        mg = {t: res[k][t] - len_auc[t] for t in TASKS if t in res[k] and t in len_auc}
        summary["margin"][f"{ex}|{rule}"] = {"per_task": mg, "beats": int(sum(v > 0 for v in mg.values())),
                                             "min": float(min(mg.values())), "max": float(max(mg.values()))}
    json.dump({"tasks": res, "summary": summary}, open(out + ".json", "w"), indent=1)
    Lr = ["# Round 6: length-only explainer (masked byte CNN)", "",
          f"Length only: FC {summary['length']['fc']:.2f} (below chance on {summary['length_below_chance']}/7), recall "
          f"{summary['length']['recall']:.2f}, AUROC {summary['length']['auroc']:.2f}, chance {summary['length']['chance']:.2f}",
          "Per task FC / AUROC: " + ", ".join(f"{t} {res['length|-|fc'][t]:.2f}/{len_auc[t]:.2f}" for t in TASKS),
          f"Equal-length pairs: total {summary['pairs']['total']}, per run {summary['pairs']['min']}-{summary['pairs']['max']}", "",
          "| explainer | rule | beats length (tasks) | margin min..max |", "|---|---|---|---|"]
    for k, v in sorted(summary["margin"].items()):
        ex, rule = k.split("|")
        Lr.append(f"| {ex} | {rule} | {v['beats']}/7 | {v['min']:+.2f}..{v['max']:+.2f} |")
    open(out + ".md", "w").write("\n".join(Lr) + "\n")
    print("\n".join(Lr))


if __name__ == "__main__":
    main()


def cut_sensitivity(pat, cuts=(0.02, 0.05, 0.10, 0.20)):
    """Length-only AUROC and the saliency - IG-data AUROC gap when the necessity rule's minimum relative
    effect (min_rel, 5% in the paper) is varied: used = excess > 3 SE and excess > min_rel x largest excess."""
    from r5_analysis import RULES as _R
    from sklearn.metrics import roc_auc_score
    out = defaultdict(lambda: defaultdict(list))
    for f in sorted(glob.glob(pat)):
        r = json.load(open(f)); task = r["task"]; z = np.load(f[:-5] + ".npz")
        g = r["cnn"]["gt"]; fields = g["fields"]; cand = g["candidates"]; ci = [fields.index(c) for c in cand]
        S = g["summary"]; E = np.array([S[c]["excess"] for c in cand]); SE = np.array([S[c].get("excess_se", 0) for c in cand])
        maps = z["maps_gt"]
        L = np.stack([(maps == FM.RID[x]).sum(1) for x in fields], 1).astype(float).mean(0)[ci]
        att = {ru: cnn_attrs(z, fields, ru) for ru in ("mean", "sum")}
        for c in cuts:
            used = (E > 3 * SE) & (E > c * E.max())
            if not 0 < used.sum() < len(used):
                continue
            out[c]["length"].append((task, roc_auc_score(used, L)))
            for ru in ("mean", "sum"):
                for ex in ("Saliency", "IG, data baseline"):
                    out[c][f"{ru}|{ex}"].append((task, roc_auc_score(used, np.atleast_2d(att[ru][ex]).mean(0)[ci])))
            out[c]["n_used"].append((task, float(used.sum())))
    res = {}
    for c, d in out.items():
        pooled_ = {k: pooled({t: float(np.mean([v for tt, v in vals if tt == t])) for t in {tt for tt, _ in vals}}) for k, vals in d.items()}
        res[str(c)] = {"length_auroc": pooled_["length"], "n_used": pooled_["n_used"],
                       "gap_mean": pooled_["mean|Saliency"] - pooled_["mean|IG, data baseline"],
                       "gap_sum": pooled_["sum|Saliency"] - pooled_["sum|IG, data baseline"]}
    return res


