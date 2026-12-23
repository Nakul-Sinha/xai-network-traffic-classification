"""Summarise round-3 deletion curves (results_v3/e5): share of oracle AOPC per explainer and its
relation to the necessity audit (FC on half A). Usage: python -I e5_summary_v3.py DIR OUTPREFIX"""
import glob, json, os, sys
import numpy as np
from scipy.stats import spearmanr

d, out = sys.argv[1], sys.argv[2]
rows = []
for f in sorted(glob.glob(os.path.join(d, "e5v3_*.json"))):
    r = json.load(open(f))
    b = os.path.basename(f)[5:-5]
    kind = "synthetic" if b.startswith("synth") else "real"
    cell = b.rsplit("_seed", 1)[0]
    for fam in ("cnn", "rf"):
        if fam not in r:
            continue
        c = r[fam]
        for op, curves in c["deletion"].items():
            for ex, v in curves.items():
                if ex in ("ORACLE", "RANDOM"):
                    continue
                a = c["audit_halfA"].get(ex, {})
                rows.append(dict(kind=kind, cell=cell, seed=r.get("seed"), fam=fam, op=op, ex=ex,
                                 share=v.get("share_of_oracle"), fc=a.get("fc"), recall=a.get("recall"),
                                 auroc=a.get("auroc")))
        for k, t in c.get("kendall_tau_out", {}).items():
            rows.append(dict(kind=kind, cell=cell, seed=r.get("seed"), fam=fam, op="tau:" + k, ex=None, share=t))
lines = []
summ = {}
for kind in ("synthetic", "real"):
    for fam in ("cnn", "rf"):
        R = [x for x in rows if x["kind"] == kind and x["fam"] == fam and x["op"] == "packetdo"]
        if not R:
            continue
        lines.append(f"\n## {kind} {fam} (PacketDO deletion): share of oracle AOPC vs half-A audit")
        lines.append("| explainer | share of oracle (mean, min-max) | FC half A | recall half A |")
        lines.append("|---|---|---|---|")
        for ex in sorted({x["ex"] for x in R}):
            s = np.array([x["share"] for x in R if x["ex"] == ex], float)
            fc = np.array([x["fc"] for x in R if x["ex"] == ex and x["fc"] is not None], float)
            rc = np.array([x["recall"] for x in R if x["ex"] == ex and x["recall"] is not None], float)
            lines.append(f"| {ex} | {s.mean():.2f} ({s.min():.2f}-{s.max():.2f}) | {np.nanmean(fc):.2f} | {np.nanmean(rc):.2f} |")
            summ[f"{kind}|{fam}|{ex}"] = dict(share=float(s.mean()), share_min=float(s.min()), share_max=float(s.max()),
                                              fc=float(np.nanmean(fc)), recall=float(np.nanmean(rc)))
        # within-run rank agreement between deletion share and FC (lower FC should mean higher share)
        rhos = []
        for key in {(x["cell"], x["seed"]) for x in R}:
            Q = [x for x in R if (x["cell"], x["seed"]) == key and x["fc"] is not None]
            s, fc = [x["share"] for x in Q], [x["fc"] for x in Q]
            if len(set(s)) > 1 and len(set(fc)) > 1:
                rhos.append(spearmanr(s, fc).correlation)
        rhos = np.array(rhos, float)
        lines.append(f"\nSpearman(share, FC) within runs: mean {np.nanmean(rhos):+.2f}, n={len(rhos)} runs with variation "
                     f"(negative = deletion agrees with the audit)")
        # runs in which every explainer reaches >=0.95 of oracle
        tied = 0
        keys = {(x["cell"], x["seed"]) for x in R}
        for key in keys:
            if min(x["share"] for x in R if (x["cell"], x["seed"]) == key) >= 0.95:
                tied += 1
        lines.append(f"Runs where every explainer reaches >=95% of oracle: {tied}/{len(keys)}")
        summ[f"{kind}|{fam}|rho"] = float(np.nanmean(rhos))
        summ[f"{kind}|{fam}|tied"] = [tied, len(keys)]
        T = [x for x in rows if x["kind"] == kind and x["fam"] == fam and str(x["op"]).startswith("tau:packetdo|")]
        for k in sorted({x["op"] for x in T}):
            v = np.array([x["share"] for x in T if x["op"] == k], float)
            lines.append(f"Kendall tau {k[4:]}: mean {np.nanmean(v):+.2f}")
            summ[f"{kind}|{fam}|{k}"] = float(np.nanmean(v))
open(out + ".md", "w").write("\n".join(lines) + "\n")
json.dump(summ, open(out + ".json", "w"), indent=1)
print("\n".join(lines))
