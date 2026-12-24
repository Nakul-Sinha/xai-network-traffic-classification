"""Statistical tests for the revision's main comparisons.

1. Paired Wilcoxon signed-rank tests across runs (same task, seed and model) between explainers.
2. Accuracy-based vs output-level false confidence, paired per run and explainer.
3. Packet bootstrap (B=1000) of false confidence for each run: resample the ground-truth packets,
   recompute the explainer's mean attribution and named set with the reference labels fixed.
Writes stats.json and stats.md next to the results.
"""
import json, os, sys, glob
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/user/v2/Experiments")
import results_lib as RL
from benchmark import groundtruth_v2 as GT2

OUT = os.path.join(RL.ROOT, "stats"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(0)


def paired(df, a, b, metric="fc"):
    k = ["group", "setting", "variant", "seed"]
    A = df[df.explainer == a].set_index(k)[metric]
    B = df[df.explainer == b].set_index(k)[metric]
    j = A.index.intersection(B.index)
    if len(j) < 5:
        return None
    x, y = A.loc[j].values.astype(float), B.loc[j].values.astype(float)
    d = x - y
    p = float(wilcoxon(x, y, zero_method="zsplit").pvalue) if np.any(d != 0) else 1.0
    return {"a": a, "b": b, "n": int(len(j)), "mean_a": float(x.mean()), "mean_b": float(y.mean()),
            "mean_diff": float(d.mean()), "a_greater": int((d > 0).sum()), "b_greater": int((d < 0).sum()),
            "p": p}


def fc_from(attr, labels, fields, named_frac=0.2):
    g = np.abs(np.atleast_2d(attr)).mean(0)
    used = np.array([labels[f] != "unused" for f in fields])
    named = g >= named_frac * (g.max() if g.max() > 0 else 1)
    return (named & ~used).sum() / max(named.sum(), 1)


def bootstrap_run(json_path, npz_path, fam, explainers, B=1000):
    r = json.load(open(json_path)); z = np.load(npz_path)
    gt = r[fam]["gt"]; fields = gt["fields"]; labels = gt["labels"]
    pre = "" if fam in ("etbert", "yatc") else f"{fam}_"
    out = {}
    for ex in explainers:
        key = f"{pre}attr::{ex}"
        if key not in z.files or z[key].ndim != 2:
            continue
        A = z[key]
        point = fc_from(A, labels, fields)
        bs = [fc_from(A[rng.integers(0, len(A), len(A))], labels, fields) for _ in range(B)]
        out[ex] = {"fc": float(point), "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5))}
    return out


def _runs():
    """(json, npz, fam, scope, nulls) for the synthetic binary runs and the real runs (masked, unmasked)."""
    for jp in sorted(glob.glob(os.path.join(RL.ROOT, "synthetic_x", "audit_v2_p*_x_seed*.json"))):
        for fam in ("cnn", "rf"):
            yield jp, jp.replace(".json", ".npz"), fam, "synthetic", "tcp.sport"
    for jp in sorted(glob.glob(os.path.join(RL.ROOT, "real_x", "real_v2x_*_seed*.json"))):
        r = json.load(open(jp))
        scope = "real" if r["mask"] == "ip" else "real_unmasked"
        for fam in ("cnn", "rf", "xgb"):
            yield jp, jp.replace(".json", ".npz"), fam, scope, list(r["null_field"] or [])


def holm(ps):
    """Holm-Bonferroni adjusted p-values."""
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps)
    adj = np.empty(m); run = 0.0
    for i, k in enumerate(o):
        run = max(run, min(1.0, (m - i) * ps[k])); adj[k] = run
    return adj


def sensitivity():
    """False confidence under other naming thresholds and other necessity rules (k_se, min_rel)."""
    thr = [0.1, 0.2, 0.3, 0.5]
    rules = [(3.0, 0.05), (2.0, 0.05), (4.0, 0.05), (3.0, 0.02), (3.0, 0.10)]
    rows = []
    for jp, npz, fam, scope, nulls in _runs():
        r = json.load(open(jp)); z = np.load(npz)
        gt = r[fam]["gt"]; fields = gt["fields"]
        for key in [k for k in z.files if k.startswith(f"{fam}_attr::")]:
            ex = key.split("::", 1)[1]
            for k_se, min_rel in rules:
                lab, _ = GT2.label_fields(gt["summary"], gt["pairs"], gt["R_sets"], nulls, k_se, min_rel)
                for t in thr:
                    rows.append({"scope": scope, "model": fam, "explainer": ex, "run": os.path.basename(jp),
                                 "k_se": k_se, "min_rel": min_rel, "thr": t, "fc": float(fc_from(z[key], lab, fields, t))})
    df = pd.DataFrame(rows)
    out = []
    for (scope, model, ex), g in df.groupby(["scope", "model", "explainer"]):
        d = {"scope": scope, "model": model, "explainer": ex}
        base = g[(g.k_se == 3.0) & (g.min_rel == 0.05)]
        d["by_threshold"] = {str(t): float(base[base.thr == t].fc.mean()) for t in thr}
        main = g[g.thr == 0.2]
        d["by_rule"] = {f"k={k},rel={m}": float(main[(main.k_se == k) & (main.min_rel == m)].fc.mean()) for k, m in rules}
        out.append(d)
    return out


def main():
    df = RL.load()
    res = {"wilcoxon": [], "acc_vs_out": [], "bootstrap": {}}
    real_ip = (df.group == "real_x") & (df.variant == "ip")
    cnn = df[(df.model == "cnn") & ((df.group == "synthetic_x") | real_ip)]
    for b in ["IntegratedGradients", "DeepSHAP", "Occlusion (zero field)", "Occlusion (global, v1)", "Grad x Input",
              "SmoothGrad", "IG, data baseline", "KernelSHAP", "LIME"]:
        for grp in ("synthetic_x", "real_x"):
            t = paired(cnn[cnn.group == grp], "Saliency", b)
            if t:
                res["wilcoxon"].append(dict(t, scope=grp.replace("_x", ""), model="cnn"))
    for fam in ("rf", "xgb"):
        tr = df[(df.model == fam) & ((df.group.isin(["synthetic_x", "flow"])) | real_ip)]
        base = "Impurity (global)" if fam == "rf" else "Gain (global)"
        for b in ["TreeSHAP path-dependent", "TreeSHAP interventional", "KernelSHAP", "LIME"]:
            t = paired(tr, base, b)
            if t:
                res["wilcoxon"].append(dict(t, scope="all", model=fam))
    for t, a in zip(res["wilcoxon"], holm([t["p"] for t in res["wilcoxon"]])):
        t["p_holm"] = float(a)
    for name, d in (("real", df[df.group == "real_x"]), ("etbert", df[df.group.isin(["etbert", "etbert_long"])])):
        x, y = d.fc_acc.astype(float).values, d.fc.astype(float).values
        ok = ~(np.isnan(x) | np.isnan(y))
        res["acc_vs_out"].append({"scope": name, "n": int(ok.sum()), "mean_acc": float(x[ok].mean()),
                                  "mean_out": float(y[ok].mean()), "acc_greater": int((x[ok] > y[ok]).sum()),
                                  "out_greater": int((x[ok] < y[ok]).sum()),
                                  "p": float(wilcoxon(x[ok], y[ok], zero_method="zsplit").pvalue)})
    # packet bootstrap on the real masked CNN runs and the synthetic runs
    exs = ["Saliency", "SmoothGrad", "Grad x Input", "IntegratedGradients", "IG, data baseline", "DeepSHAP",
           "KernelSHAP", "LIME"]
    for jp in sorted(glob.glob(os.path.join(RL.ROOT, "real_x", "real_v2x_*_ip_seed*.json"))):
        res["bootstrap"][os.path.basename(jp)] = bootstrap_run(jp, jp.replace(".json", ".npz"), "cnn", exs)
    for jp in sorted(glob.glob(os.path.join(RL.ROOT, "synthetic_x", "audit_v2_p*_x_seed*.json"))):
        res["bootstrap"][os.path.basename(jp)] = bootstrap_run(jp, jp.replace(".json", ".npz"), "cnn", exs)
    res["sensitivity"] = sensitivity()
    json.dump(res, open(os.path.join(OUT, "stats.json"), "w"), indent=1)
    lines = ["# Statistical tests", "", "## Paired Wilcoxon signed-rank tests (false confidence)", "",
             "| scope | model | A | B | n | mean A | mean B | A>B | B>A | p | p (Holm) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in res["wilcoxon"]:
        lines.append(f"| {t['scope']} | {t['model']} | {t['a']} | {t['b']} | {t['n']} | {t['mean_a']:.2f} | "
                     f"{t['mean_b']:.2f} | {t['a_greater']} | {t['b_greater']} | {t['p']:.2g} | {t['p_holm']:.2g} |")
    lines += ["", "## Accuracy-based vs output-level reference (all explainers, paired per run)", ""]
    for t in res["acc_vs_out"]:
        lines.append(f"- {t['scope']}: n={t['n']}, mean {t['mean_acc']:.2f} vs {t['mean_out']:.2f}, "
                     f"acc higher in {t['acc_greater']}, lower in {t['out_greater']}, p={t['p']:.2g}")
    lines += ["", "## Packet bootstrap of false confidence (95% percentile intervals)", "",
              "| run | explainer | FC | interval |", "|---|---|---|---|"]
    for run, d in res["bootstrap"].items():
        for ex, v in d.items():
            lines.append(f"| {run} | {ex} | {v['fc']:.2f} | [{v['lo']:.2f}, {v['hi']:.2f}] |")
    lines += ["", "## Sensitivity: naming threshold (rule k=3, rel=0.05) and necessity rule (threshold 0.2)", "",
              "| scope | model | explainer | thr 0.1 | 0.2 | 0.3 | 0.5 | k=2 | k=4 | rel=0.02 | rel=0.10 |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for d in res["sensitivity"]:
        bt, br = d["by_threshold"], d["by_rule"]
        lines.append(f"| {d['scope']} | {d['model']} | {d['explainer']} | " + " | ".join(f"{bt[t]:.2f}" for t in ("0.1", "0.2", "0.3", "0.5")) +
                     " | " + " | ".join(f"{br[k]:.2f}" for k in ("k=2.0,rel=0.05", "k=4.0,rel=0.05", "k=3.0,rel=0.02", "k=3.0,rel=0.1")) + " |")
    open(os.path.join(OUT, "stats.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:40]))


if __name__ == "__main__":
    main()
