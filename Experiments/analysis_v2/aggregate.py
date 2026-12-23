"""
Aggregate version-2 result files into summary tables (mean, standard deviation, n over seeds).

  python analysis_v2/aggregate.py <dir with result JSONs> [more dirs...] > summary.md

Recognises synthetic files (audit_v2_*.json), real-packet files (real_v2_*.json), ET-BERT files
(etbert_v2_*.json) and operator files (ood_v2_*.json). Writes Markdown to stdout and a flat CSV of
every (cell, model, explainer, metric) value next to the first directory.
"""
import csv, glob, json, os, sys
from collections import defaultdict
import numpy as np

METRICS = ["fc_v1_acc", "fc_v2_unused", "fc_v2_not_necessary", "auroc_used_vs_unused", "mass_on_unused",
           "rho_Nout", "local_rho_mean", "local_top1_agree"]


def rows_from(path):
    r = json.load(open(path))
    name = os.path.basename(path)
    if name.startswith("audit_v2_"):
        group = f"synthetic p={r['p']}"
        fams = ["cnn", "rf"]
    elif name.startswith("real_v2_"):
        group = f"{r['task']} mask={r['mask']}"
        fams = [f for f in ("cnn", "rf", "xgb") if f in r]
    elif name.startswith("etbert_v2_"):
        group = f"{r['task']} {r['variant']}"
        fams = ["etbert"]
    else:
        return []
    out = []
    for fam in fams:
        g = r[fam]["gt"]
        acc = r[fam].get("test_acc", r.get("test_acc", g.get("acc")))
        labels = g["labels"]
        base = {"group": group, "seed": r["seed"], "model": fam, "acc": acc,
                "n_necessary": sum(v == "necessary" for v in labels.values()),
                "n_redundant": sum(v == "redundant" for v in labels.values()),
                "necessary": "+".join(sorted(f for f, v in labels.items() if v == "necessary")),
                "R": g.get("R")}
        for expl, a in r[fam]["audit"].items():
            out.append({**base, "explainer": expl, **{m: a.get(m) for m in METRICS}})
    return out


def fmt(vals):
    v = np.array([x for x in vals if x is not None and not (isinstance(x, float) and np.isnan(x))], dtype=float)
    if len(v) == 0:
        return "n/a"
    return f"{v.mean():.2f} ± {v.std(ddof=1):.2f}" if len(v) > 1 else f"{v.mean():.2f}"


def main():
    dirs = sys.argv[1:] or ["."]
    rows = []
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "*.json"))):
            try:
                rows += rows_from(p)
            except Exception as e:
                print(f"<!-- skipped {p}: {e} -->")
    if not rows:
        print("no result files"); return
    with open(os.path.join(dirs[0], "summary_rows.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    by = defaultdict(list)
    for r in rows:
        by[(r["group"], r["model"], r["explainer"])].append(r)
    print("| setting | model | explainer | seeds | accuracy | FC (paper def.) | FC (v2, unused) | AUROC used vs unused | mass on unused | local rho |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for (g, m, e), rs in sorted(by.items()):
        print(f"| {g} | {m} | {e} | {len(rs)} | {fmt([r['acc'] for r in rs])} | {fmt([r['fc_v1_acc'] for r in rs])} | "
              f"{fmt([r['fc_v2_unused'] for r in rs])} | {fmt([r['auroc_used_vs_unused'] for r in rs])} | "
              f"{fmt([r['mass_on_unused'] for r in rs])} | {fmt([r['local_rho_mean'] for r in rs])} |")
    print("\nNecessary fields per cell (model: seeds -> set)\n")
    seen = set()
    for r in rows:
        k = (r["group"], r["model"], r["seed"])
        if k in seen:
            continue
        seen.add(k)
        print(f"- {r['group']} / {r['model']} / seed {r['seed']}: necessary = {r['necessary'] or 'none'}; "
              f"redundant = {r['n_redundant']}; R = {r['R']}")


if __name__ == "__main__":
    main()
