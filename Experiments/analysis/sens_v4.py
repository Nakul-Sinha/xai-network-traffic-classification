"""Round-4 sensitivity analysis on the real-traffic runs (IP masked): recompute labels with other
necessity rules and rescore stored field attributions with other naming thresholds.
Also: where each explainer ranks the field with the largest excess (top-rank hit).
Usage: python sens_v4.py RESULTS_DIR OUT_PREFIX   (run from /home/user/v2/Experiments so benchmark/ imports)"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.getcwd())
from benchmark import groundtruth_v2 as GT2
from benchmark import explainers_v2 as EX2

d, out = sys.argv[1], sys.argv[2]
SAL = ("Saliency", "SmoothGrad")
DATA = ("IG, data baseline", "DeepSHAP", "KernelSHAP")
res = defaultdict(lambda: defaultdict(list))     # (setting, fam, ex) -> task -> [fc, recall, auroc]
top = defaultdict(lambda: defaultdict(list))     # (fam, ex) -> task -> rank of the max-excess field
nused = defaultdict(lambda: defaultdict(list))   # (setting, fam) -> task -> (used, candidates)
for f in sorted(glob.glob(os.path.join(d, "real_v4_*_ip_seed*.json"))):
    r = json.load(open(f)); task = r["task"]
    z = np.load(f[:-5] + ".npz")
    for fam in ("cnn", "rf", "xgb"):
        g = r[fam]["gt"]
        vis = [x for x in g["fields"] if x not in set(g["invisible"] or [])]
        settings = {}
        for k in (2.0, 3.0, 4.0):
            for rel in (0.02, 0.05, 0.10, 0.20):
                lab, cut = GT2.label_fields_matched(g["summary"], g["pairs"], g["R_sets"], vis, k_se=k, min_rel=rel)
                settings[f"k{k:g}_rel{rel:g}"] = (lab, cut["candidates"])
        attrs = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith(f"{fam}_attr::")}
        for sname, (lab, cand) in settings.items():
            gt = {"fields": g["fields"], "labels": lab, "candidates": cand, "summary": g["summary"]}
            nused[(sname, fam)][task].append((sum(lab[c] != "unused" for c in cand), len(cand)))
            for thr in (0.1, 0.2, 0.3, 0.5):
                if sname != "k3_rel0.05" and thr != 0.2:
                    continue
                for ex, A in attrs.items():
                    a = EX2.audit_v3(A, gt, named_frac=thr)
                    res[(f"{sname}_thr{thr:g}", fam, ex)][task].append((a["fc"], a["recall"], a.get("auroc", np.nan)))
        # rank of the field with the largest excess among candidates, in each explainer's global ranking
        cand = g["candidates"]
        best = max(cand, key=lambda c: g["summary"][c]["excess"])
        for ex, A in attrs.items():
            gl = np.abs(np.atleast_2d(A)).mean(0)
            order = sorted(cand, key=lambda c: -gl[g["fields"].index(c)])
            top[(fam, ex)][task].append(order.index(best) + 1)

SRC = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN",
       "ustc2": "USTC", "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT"}

def smean(task_vals):
    """Mean of source means, where a source mean is the mean of its task means."""
    by = defaultdict(list)
    for t, v in task_vals.items():
        if not np.isnan(v):
            by[SRC[t]].append(v)
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")

def tmean(by_task, i):
    return smean({t: float(np.nanmean([v[i] for v in vs])) for t, vs in by_task.items()})

summary, L = {}, ["# Round-4 sensitivity (real traffic, IP masked, seven tasks; mean of source means)", ""]
L += ["## Used candidates per run under each necessity rule (CNN / RF / XGB)", "",
      "| rule | CNN used/cand | RF used/cand | XGB used/cand |", "|---|---|---|---|"]
for s in sorted({k[0] for k in nused}):
    cells = []
    for fam in ("cnn", "rf", "xgb"):
        bt = nused[(s, fam)]
        u = smean({t: np.mean([a for a, b in v]) for t, v in bt.items()}); c = smean({t: np.mean([b for a, b in v]) for t, v in bt.items()})
        ch = smean({t: np.mean([(b - a) / b for a, b in v]) for t, v in bt.items()})
        cells.append(f"{u:.1f}/{c:.1f} (chance {ch:.2f})"); summary[f"nused|{s}|{fam}"] = [float(u), float(c)]
        summary[f"chance|{s}|{fam}"] = float(ch)
    L.append(f"| {s} | " + " | ".join(cells) + " |")
for fam in ("cnn", "rf", "xgb"):
    L += ["", f"## {fam.upper()}: FC / recall / AUROC under each setting", ""]
    exs = sorted({k[2] for k in res if k[1] == fam})
    sets = sorted({k[0] for k in res if k[1] == fam})
    L.append("| setting | " + " | ".join(exs) + " |"); L.append("|---" * (len(exs) + 1) + "|")
    for s in sets:
        row = []
        for ex in exs:
            bt = res[(s, fam, ex)]
            fc, rc, au = tmean(bt, 0), tmean(bt, 1), tmean(bt, 2)
            row.append(f"{fc:.2f}/{rc:.2f}/{au:.2f}")
            rule = s.rsplit("_thr", 1)[0]
            above = [t for t, vs in bt.items()
                     if np.mean([v[0] for v in vs]) > np.mean([(b - a) / b for a, b in nused[(rule, fam)][t]]) + 1e-9]
            summary[f"{s}|{fam}|{ex}"] = dict(fc=fc, recall=rc, auroc=au, tasks_above_chance=sorted(above))
        L.append(f"| {s} | " + " | ".join(row) + " |")
    # gap sensitivity vs data baseline per setting
    if fam == "cnn":
        L += ["", "Saliency minus mean(data-baseline) per setting: FC gap, AUROC gap", ""]
        for s in sets:
            g_fc = summary[f"{s}|cnn|Saliency"]["fc"] - np.mean([summary[f"{s}|cnn|{e}"]["fc"] for e in DATA])
            g_au = summary[f"{s}|cnn|Saliency"]["auroc"] - np.mean([summary[f"{s}|cnn|{e}"]["auroc"] for e in DATA])
            ab = summary[f"{s}|cnn|Saliency"]["tasks_above_chance"]
            abd = max(len(summary[f"{s}|cnn|{e}"]["tasks_above_chance"]) for e in DATA)
            L.append(f"- {s}: FC gap {g_fc:+.2f}, AUROC gap {g_au:+.2f}; chance {summary['chance|' + s.rsplit('_thr', 1)[0] + '|cnn']:.2f}; "
                     f"saliency above chance on {len(ab)}/7 tasks {ab}; data-baseline methods at most {abd}/7")
            summary[f"gap|{s}"] = dict(fc=float(g_fc), auroc=float(g_au))
L += ["", "## Rank of the field with the largest excess in each explainer's global ranking", "",
      "| model | explainer | share of runs ranked 1st | share within top 2 | mean rank |", "|---|---|---|---|---|"]
for (fam, ex), bt in sorted(top.items()):
    allr = np.array([x for v in bt.values() for x in v])
    L.append(f"| {fam} | {ex} | {np.mean(allr == 1):.2f} | {np.mean(allr <= 2):.2f} | {allr.mean():.1f} |")
    summary[f"top|{fam}|{ex}"] = dict(first=float(np.mean(allr == 1)), top2=float(np.mean(allr <= 2)), mean=float(allr.mean()))
open(out + ".md", "w").write("\n".join(L) + "\n")
json.dump(summary, open(out + ".json", "w"), indent=1)
print("\n".join(L))
