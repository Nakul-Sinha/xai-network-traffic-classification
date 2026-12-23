"""Round 9: rank of the most-used field (largest excess) in every address-masked CNN run.

Usage (from the Experiments folder):
  python analysis/r9_top_rank.py RESULTS_V5_REAL RESULTS_V4_REAL OUT.json OUT.tex
Reads real_v5_{task}_ip_seed*.json/.npz (falling back to real_v4 for runs without a 'cnn' block),
pools the saved per-byte scores by the sum and by |signed sum|, and counts the runs in which the
most-used field is ranked first and first or second. Length is the field's mean byte count.
"""
import glob, json, os, sys
import numpy as np

TASKS = ["iscx2", "iscx_vpn_apps", "iscx_nonvpn_apps", "ustc2", "ustc_malware", "ustc_all", "vnat_apps"]
EX = ["Saliency", "IG, data baseline", "DeepSHAP", "KernelSHAP"]
RULES = {"sum": lambda x: np.abs(x).sum(1), "signed_sum": lambda x: np.abs(x.sum(1))}


def runs(v5, v4):
    for t in TASKS:
        for f in sorted(glob.glob(os.path.join(v5, f"real_v5_{t}_ip_seed*.json"))):
            r = json.load(open(f))
            if "cnn" not in r:
                f = os.path.join(v4, os.path.basename(f).replace("real_v5", "real_v4"))
                r = json.load(open(f))
            yield t, f, r["cnn"]["gt"], np.load(f.replace(".json", ".npz"))


def rank(s, top):
    return int((s > s[top]).sum()) + 1


def main(v5, v4, out_json, out_tex):
    R = {}
    for t, f, g, z in runs(v5, v4):
        fl = g["fields"]; c = [i for i, x in enumerate(fl) if x in set(g["candidates"])]
        top = int(np.argmax([g["summary"][fl[i]]["excess"] for i in c])); m = z["maps_gt"]
        for e in EX:
            b = z["cnn_byte::" + e]; mm = m[:len(b)]
            for h, fn in RULES.items():
                s = np.array([fn(np.where(mm == i, b, 0.0).astype(float)).mean() for i in c])
                R.setdefault(f"{e}|{h}", []).append([t, os.path.basename(f), rank(s, top)])
        L = np.array([(m == i).sum(1).mean() for i in c])
        R.setdefault("length|-", []).append([t, os.path.basename(f), rank(L, top)])
    S = {k: {"runs": len(v), "first": sum(x[2] == 1 for x in v), "first_or_second": sum(x[2] <= 2 for x in v),
             "worst": max(x[2] for x in v)} for k, v in R.items()}
    json.dump({"summary": S, "runs": R}, open(out_json, "w"), indent=1)
    lab = {"sum": "sum", "signed_sum": "$|\\Sigma|$", "-": "--"}
    rows = [f"{k.split('|')[0].replace('IG, data baseline', 'IG (data baseline)')} & {lab[k.split('|')[1]]} & {v['first']} & "
            f"{v['first_or_second']} & {v['worst']} \\\\" for k, v in S.items()]
    tex = ["\\par\\medskip\\noindent\\begin{minipage}{\\linewidth}", "\\textbf{Rank of the most-used field}\\par\\smallskip\\noindent",
           "Runs (of 35) in which the field with the largest excess is ranked first, or first or second, and its worst rank, "
           "from the saved byte scores (script \\texttt{r9\\_top\\_rank.py}). These are shares of all 35 runs (for the data-baseline "
           "methods under $|\\Sigma|$, 77--86\\%); the main text averages the share over the four sources, which gives 72--84\\%.\\par\\noindent",
           "\\begingroup\\footnotesize", "\\begin{tabular}{llccc}", "\\toprule",
           "Scorer & rule & first & first or second & worst rank \\\\", "\\midrule"] + rows + ["\\bottomrule", "\\end{tabular}", "\\endgroup", "\\end{minipage}\\par\\medskip", ""]
    open(out_tex, "w").write("\n".join(tex) + "\n")
    for k, v in S.items():
        print(k, v)


if __name__ == "__main__":
    main(*sys.argv[1:5])
