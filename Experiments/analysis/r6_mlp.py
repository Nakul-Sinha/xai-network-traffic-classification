"""Round 6: audit of the second byte-level model (a two-layer MLP over the 80-byte window, BYTE_ARCH=mlp).

For each run of the MLP, and for the CNN runs of the same tasks, this script computes the audit under the
mean, the sum and the absolute signed sum, the length-only explainer (same score for every byte, summed
within the field), the number of tasks on which each explainer's AUROC beats length, and the concordance on
equal-length (used, unused) candidate pairs. Pooled values are means of source means (one task per source
in the MLP design, so the mean of task means).

Usage (from the Experiments folder):
  python analysis/r6_mlp.py OUT_PREFIX 'GLOB_OF_MLP_JSON' 'GLOB_OF_CNN_JSON'
Writes OUT_PREFIX.json and OUT_PREFIX.md.
"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(os.getcwd(), "analysis"))
from benchmark import explainers_v2 as EX2
from realdata_v2 import fieldmap as FM
from derive_rule_root import cnn_attrs
from r5_analysis import extra_scores

SOURCE = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN", "ustc2": "USTC",
          "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT"}
RULES = ("mean", "sum", "signed_sum")


def pooled(d):
    by = defaultdict(list)
    for t, v in d.items():
        if v == v:
            by[SOURCE[t]].append(v)
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")


def collect(pat, tasks=None):
    S = defaultdict(lambda: defaultdict(list))
    for f in sorted(glob.glob(pat)):
        r = json.load(open(f))
        task = r["task"]
        if tasks is not None and task not in tasks:
            continue
        z = np.load(f[:-5] + ".npz")
        g = r["cnn"]["gt"]; fields = g["fields"]
        gt = {"fields": fields, "labels": g["labels"], "candidates": g["candidates"], "summary": g["summary"]}
        S[("meta", "-", "acc")][task].append(r["cnn"].get("test_acc", np.nan))
        cand = g["candidates"]
        S[("meta", "-", "n_cand")][task].append(len(cand))
        S[("meta", "-", "n_used")][task].append(sum(g["labels"][c] != "unused" for c in cand))
        maps = z["maps_gt"]
        L = np.stack([(maps == FM.RID[x]).sum(1) for x in fields], 1).astype(float)
        au = EX2.audit_v3(L, gt)
        for m in ("fc", "recall", "auroc", "chance"):
            S[("length", "-", m)][task].append(au[m])
        lengths = np.array([L[L[:, j] > 0, j].mean() if (L[:, j] > 0).any() else 0.0 for j in range(len(fields))])
        for rule in RULES:
            for ex, A in cnn_attrs(z, fields, rule).items():
                a = EX2.audit_v3(A, gt)
                for m in ("fc", "recall", "auroc"):
                    S[(ex, rule, m)][task].append(a[m])
                e = extra_scores(A, gt, lengths)
                S[(ex, rule, "top1")][task].append(e["top1"])
                if rule == "mean":
                    S[(ex, "-", "pairs_eq")][task].append(e["pairs_eq"])
                    S[(ex, "-", "n_pairs_eq")][task].append(e["n_pairs_eq"])
        # which fields are used, for the length link
        for c in cand:
            S[("field_used", c, "share")][task].append(float(g["labels"][c] != "unused"))
    return {"|".join(k): {t: float(np.nanmean(v)) if len(v) else float("nan") for t, v in d.items()}
            for k, d in S.items()}, {t: len(v) for t, v in S[("meta", "-", "acc")].items()}


def summarize(res):
    len_auc = res["length|-|auroc"]; chance = res["length|-|chance"]
    out = {"pooled": {k: pooled(v) for k, v in res.items()}, "beats_length": {}, "below_chance": {}}
    for k, v in res.items():
        ex, rule, m = k.split("|")
        if m == "auroc" and ex not in ("length", "meta"):
            out["beats_length"][f"{ex}|{rule}"] = int(sum(v[t] > len_auc[t] for t in v if t in len_auc))
        if m == "fc" and ex != "meta":
            out["below_chance"][f"{ex}|{rule}"] = int(sum(v[t] < chance[t] for t in v if t in chance))
    return out


def main():
    out, pat_mlp, pat_cnn = sys.argv[1], sys.argv[2], sys.argv[3]
    mlp, n_mlp = collect(pat_mlp)
    cnn, n_cnn = collect(pat_cnn, tasks=set(mlp["meta|-|acc"]))
    R = {"mlp": {"tasks": mlp, "runs": n_mlp, **summarize(mlp)}, "cnn_same_tasks": {"tasks": cnn, "runs": n_cnn, **summarize(cnn)}}
    json.dump(R, open(out + ".json", "w"), indent=1)
    exs = ["Saliency", "SmoothGrad", "Grad x Input", "IntegratedGradients", "IG, data baseline", "DeepSHAP",
           "KernelSHAP", "LIME", "Occlusion (zero field)"]
    lines = [f"# MLP audit (runs per task: {n_mlp}); CNN on the same tasks (runs: {n_cnn})", ""]
    for name, D in (("MLP", R["mlp"]), ("CNN", R["cnn_same_tasks"])):
        P = D["pooled"]
        lines += [f"## {name}", f"acc {P['meta|-|acc']:.3f}  used {P['meta|-|n_used']:.1f}/{P['meta|-|n_cand']:.1f}  "
                  f"chance {P['length|-|chance']:.2f}  length FC {P['length|-|fc']:.2f} AUROC {P['length|-|auroc']:.2f} "
                  f"(below chance on {D['below_chance'].get('length|-', 0)} tasks)", "",
                  "| explainer | " + " | ".join(f"{r} FC / AUROC / >len" for r in RULES) + " | eq-len conc |", "|---|---|---|---|---|"]
        for ex in exs:
            cells = []
            for r in RULES:
                k = f"{ex}|{r}"
                if f"{k}|auroc" not in P:
                    cells.append("-"); continue
                cells.append(f"{P[k + '|fc']:.2f} / {P[k + '|auroc']:.2f} / {D['beats_length'].get(k, 0)}")
            pe = P.get(f"{ex}|-|pairs_eq", float("nan"))
            lines.append(f"| {ex} | " + " | ".join(cells) + f" | {pe:.2f} |")
        lines += ["", "per task: acc, used/cand, length AUROC, saliency AUROC mean/sum, IG-data AUROC mean/sum"]
        T = D["tasks"]
        for t in sorted(T["meta|-|acc"]):
            lines.append(f"- {t}: {T['meta|-|acc'][t]:.3f}, {T['meta|-|n_used'][t]:.1f}/{T['meta|-|n_cand'][t]:.1f}, "
                         f"{T['length|-|auroc'][t]:.2f}, {T['Saliency|mean|auroc'][t]:.2f}/{T['Saliency|sum|auroc'][t]:.2f}, "
                         f"{T['IG, data baseline|mean|auroc'][t]:.2f}/{T['IG, data baseline|sum|auroc'][t]:.2f}")
        lines.append("")
    open(out + ".md", "w").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
