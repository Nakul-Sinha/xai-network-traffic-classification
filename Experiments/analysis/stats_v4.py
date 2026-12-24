"""Round-4 statistics over tasks (task means; the paper pools by source, see r4_analysis.py).

For every model family, mask and explainer: per-task means over seeds with a seed-bootstrap 95% CI,
pooled means with a hierarchical bootstrap (tasks, then seeds within tasks), and for the planned
contrasts an exact sign-flip test over task means plus a random-intercept mixed model on the run-level
differences (statsmodels, when installed). With T tasks the smallest two-sided sign-flip p is 2/2^T,
so the per-task effects and the number of tasks agreeing in sign are reported beside every p.

Usage: python stats_v3.py RESULTS_DIR [RESULTS_DIR ...] --out OUT_PREFIX
"""
import argparse, glob, itertools, json, os
from collections import defaultdict
import numpy as np

METRICS = ("fc", "recall", "chance", "auroc", "prec_at_k", "f1", "mass_unused")
CONTRASTS = {  # (A, B): A minus B on the given metric; planned before seeing round-3 results
    "cnn": [("Saliency", "IG, data baseline"), ("Saliency", "DeepSHAP"), ("Saliency", "KernelSHAP"),
            ("IntegratedGradients", "IG, data baseline"), ("Saliency", "IntegratedGradients"),
            ("LIME", "KernelSHAP"), ("SmoothGrad", "Saliency")],
    "rf": [("KernelSHAP", "TreeSHAP interventional"), ("LIME", "TreeSHAP interventional"),
           ("Impurity (global)", "TreeSHAP interventional")],
    "xgb": [("KernelSHAP", "TreeSHAP interventional"), ("LIME", "TreeSHAP interventional"),
            ("Impurity (global)", "TreeSHAP interventional")],
}
FAMILIES = ("cnn", "rf", "xgb")


def load(dirs, audit_key="audit"):
    rows = []
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, "real_v4_*.json"))):
            r = json.load(open(f))
            for fam in FAMILIES:
                if fam not in r or audit_key not in r[fam]:
                    continue
                for ex, a in r[fam][audit_key].items():
                    row = {"task": r["task"], "mask": r["mask"], "seed": r["seed"], "fam": fam, "ex": ex,
                           "acc": r[fam].get("test_acc")}
                    for m in METRICS:
                        if m in a and a[m] is not None:
                            row[m] = float(a[m])
                    rows.append(row)
    return rows


def boot_ci(x, rng, B=4000):
    x = np.asarray(x, float)
    if len(x) < 2:
        return (float(x.mean()), float(x.mean())) if len(x) else (np.nan, np.nan)
    bs = rng.choice(x, size=(B, len(x)), replace=True).mean(1)
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def hier_boot(by_task, rng, B=4000):
    """by_task: {task: array of seed values}. Resample tasks, then seeds within each drawn task."""
    tasks = list(by_task)
    out = np.empty(B)
    for b in range(B):
        pick = rng.choice(len(tasks), size=len(tasks), replace=True)
        out[b] = np.mean([rng.choice(by_task[tasks[i]], size=len(by_task[tasks[i]]), replace=True).mean()
                          for i in pick])
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def sign_flip(task_means):
    """Exact two-sided sign-flip test of mean(task_means) = 0."""
    d = np.asarray(task_means, float)
    obs = abs(d.mean())
    flips = np.array(list(itertools.product([1, -1], repeat=len(d))))
    null = np.abs((flips * d).mean(1))
    return float((null >= obs - 1e-12).mean())


def mixed(diffs, groups):
    try:
        import statsmodels.formula.api as smf
        import pandas as pd
    except ImportError:
        return None
    df = pd.DataFrame({"d": diffs, "task": groups})
    if df["task"].nunique() < 3 or np.allclose(df["d"].std(), 0):
        return None
    try:
        fit = smf.mixedlm("d ~ 1", df, groups=df["task"]).fit(reml=True)
        ci = fit.conf_int().loc["Intercept"].tolist()
        return {"est": float(fit.params["Intercept"]), "p": float(fit.pvalues["Intercept"]),
                "ci": [float(ci[0]), float(ci[1])], "group_var": float(fit.cov_re.iloc[0, 0])}
    except Exception as e:  # singular fits on tiny groups
        return {"error": str(e)[:120]}


def summarize(rows, rng):
    out = {}
    cells = defaultdict(list)
    for r in rows:
        cells[(r["fam"], r["mask"], r["ex"])].append(r)
    for (fam, mask, ex), rs in sorted(cells.items()):
        ent = {"n_runs": len(rs), "tasks": {}}
        for m in METRICS:
            by_task = defaultdict(list)
            for r in rs:
                if m in r and r[m] is not None and np.isfinite(r[m]):  # AUROC is undefined without unused candidates
                    by_task[r["task"]].append(r[m])
            if not by_task:
                continue
            by_task = {t: np.array(v) for t, v in by_task.items()}
            for t, v in by_task.items():
                ent["tasks"].setdefault(t, {})[m] = {"mean": float(v.mean()), "ci": boot_ci(v, rng), "n": len(v)}
            tm = [v.mean() for v in by_task.values()]
            ent[m] = {"mean_of_tasks": float(np.mean(tm)), "ci_hier": hier_boot(by_task, rng)}
        # FC relative to its chance level (naming fields at random), per run
        by_task = defaultdict(list)
        for r in rs:
            if "fc" in r and "chance" in r:
                by_task[r["task"]].append(r["fc"] - r["chance"])
        if by_task:
            by_task = {t: np.array(v) for t, v in by_task.items()}
            tm = [v.mean() for v in by_task.values()]
            ent["fc_minus_chance"] = {"mean_of_tasks": float(np.mean(tm)), "ci_hier": hier_boot(by_task, rng),
                                      "tasks_below_chance": int(sum(x < 0 for x in tm)), "n_tasks": len(tm),
                                      "signflip_p": sign_flip(tm)}
        # how often the explainer both names no unused field and misses no used one
        ok = [r for r in rs if "fc" in r and "recall" in r]
        ent["perfect_runs"] = int(sum(r["fc"] == 0 and r["recall"] == 1 for r in ok))
        out[f"{fam}|{mask}|{ex}"] = ent
    return out


def contrasts(rows, rng, metrics=("fc", "auroc", "recall")):
    idx = {(r["fam"], r["mask"], r["ex"], r["task"], r["seed"]): r for r in rows}
    res = {}
    masks = sorted({r["mask"] for r in rows})
    for fam, pairs in CONTRASTS.items():
        for mask in masks:
            for a, b in pairs:
                for m in metrics:
                    d_by_task, diffs, groups = defaultdict(list), [], []
                    for (f, mk, ex, t, s), r in idx.items():
                        if f != fam or mk != mask or ex != a:
                            continue
                        rb = idx.get((fam, mask, b, t, s))
                        if rb is None or m not in r or m not in rb:
                            continue
                        if r[m] is None or rb[m] is None or not (np.isfinite(r[m]) and np.isfinite(rb[m])):
                            continue
                        d = r[m] - rb[m]
                        d_by_task[t].append(d); diffs.append(d); groups.append(t)
                    if len(d_by_task) < 2:
                        continue
                    by_task = {t: np.array(v) for t, v in d_by_task.items()}
                    tm = {t: float(v.mean()) for t, v in by_task.items()}
                    res[f"{fam}|{mask}|{a} - {b}|{m}"] = {
                        "mean_of_tasks": float(np.mean(list(tm.values()))),
                        "ci_hier": hier_boot(by_task, rng),
                        "per_task": {t: {"mean": tm[t], "ci": boot_ci(by_task[t], rng), "n": len(by_task[t])}
                                     for t in tm},
                        "tasks_positive": int(sum(v > 0 for v in tm.values())),
                        "tasks_negative": int(sum(v < 0 for v in tm.values())),
                        "n_tasks": len(tm), "signflip_p": sign_flip(list(tm.values())),
                        "min_possible_p": 2.0 / 2 ** len(tm), "mixed": mixed(diffs, groups), "n_runs": len(diffs)}
    return res


def holm(ps):
    order = np.argsort(ps)
    adj = np.empty(len(ps))
    run = 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - k) * ps[i]))
        adj[i] = run
    return adj


def to_md(summ, con):
    L = ["# Round-4 statistics over tasks (mean of task means; the paper pools by source)", ""]
    L.append("## Explainers: mean over tasks [hierarchical 95% CI]")
    L.append("")
    L.append("| family | mask | explainer | FC | chance | FC-chance (tasks below) | recall | AUROC | perfect runs |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for k, e in summ.items():
        fam, mask, ex = k.split("|")
        g = lambda m: (f"{e[m]['mean_of_tasks']:.2f} [{e[m]['ci_hier'][0]:.2f}, {e[m]['ci_hier'][1]:.2f}]"
                       if m in e else "-")
        fcc = e.get("fc_minus_chance")
        fcc_s = (f"{fcc['mean_of_tasks']:+.2f} ({fcc['tasks_below_chance']}/{fcc['n_tasks']})" if fcc else "-")
        L.append(f"| {fam} | {mask} | {ex} | {g('fc')} | {g('chance')} | {fcc_s} | {g('recall')} | {g('auroc')} | "
                 f"{e['perfect_runs']}/{e['n_runs']} |")
    L += ["", "## Planned contrasts (A - B), Holm over all contrasts of one metric", ""]
    L.append("| family | mask | contrast | metric | mean of tasks [CI] | tasks +/- | sign-flip p (min) | Holm | mixed p |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for m in ("fc", "auroc", "recall"):
        keys = [k for k in con if k.endswith("|" + m)]
        if not keys:
            continue
        adj = holm(np.array([con[k]["signflip_p"] for k in keys]))
        for k, a in zip(keys, adj):
            c = con[k]
            fam, mask, name, _ = k.split("|")
            mx = c["mixed"]
            mxs = f"{mx['p']:.3g}" if mx and "p" in mx else "-"
            L.append(f"| {fam} | {mask} | {name} | {m} | {c['mean_of_tasks']:+.3f} [{c['ci_hier'][0]:+.3f}, "
                     f"{c['ci_hier'][1]:+.3f}] | {c['tasks_positive']}/{c['tasks_negative']} of {c['n_tasks']} | "
                     f"{c['signflip_p']:.3f} ({c['min_possible_p']:.3f}) | {a:.3f} | {mxs} |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--audit", default="audit")
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    rows = load(a.dirs, a.audit)
    summ = summarize(rows, rng)
    con = contrasts(rows, rng)
    json.dump({"summary": summ, "contrasts": con, "n_rows": len(rows)}, open(a.out + ".json", "w"), indent=1)
    open(a.out + ".md", "w").write(to_md(summ, con))
    print(f"{len(rows)} rows -> {a.out}.json/.md")


if __name__ == "__main__":
    main()
