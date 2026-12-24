"""Round 11: main-paper Table 3 (controls) with the averaged (mean-pooled) rows of the data-baseline methods, the
averaged spread control, and the runs in which a scorer's Spearman correlation beats every model-free control.

Usage (from the Experiments folder):
  python analysis/r11_tables.py OUT_TEX CNN.json MLP.json      (outputs of analysis/r8_controls.py)
"""
import json, sys
import numpy as np

CTRL = ["length|-", "change size|sum", "change size|mean", "spread|sum", "spread|mean"]
ROWS = [("length|-", "Length (control)"), ("change size|sum", "Change size, sum (control)"),
        ("change size|mean", "Change size, mean (control)"), ("spread|sum", "Spread, sum (control)"),
        ("spread|mean", "Spread, mean (control)"), None,
        ("Saliency|mean", "Saliency, mean"), ("Saliency|sum", "Saliency, sum"),
        ("Saliency x spread|mean", "Saliency $\\times$ spread, mean"), ("Saliency x spread|sum", "Saliency $\\times$ spread, sum"),
        ("IntegratedGradients|sum", "IG (zero baseline), sum"), ("LIME|sum", "LIME, sum"), ("Occlusion|-", "Occlusion"), None,
        ("IG, data baseline|sum", "IG (data baseline), sum"), ("DeepSHAP|sum", "DeepSHAP, sum"), ("KernelSHAP|sum", "KernelSHAP, sum"),
        ("IG, data baseline|mean", "IG (data baseline), mean"), ("DeepSHAP|mean", "DeepSHAP, mean"), ("KernelSHAP|mean", "KernelSHAP, mean")]


def f2(x):
    return "--" if x is None or x != x else f"{x:.2f}"


def above_all(d, k):
    n = N = 0
    for r in d["runs"]:
        s = r["scores"]
        if k not in s:
            continue
        N += 1; n += int(all(s[k]["rho"] > s[c]["rho"] for c in CTRL if c in s and c != k))
    return n, N


def panel(d, name):
    S = d["summary"]["scores"]; nt = len(d["summary"]["tasks"]); nr = len(d["runs"])
    L = [f"\\multicolumn{{9}}{{l}}{{\\emph{{{name}: {nt} tasks, {nr} runs}}}} \\\\"]
    for row in ROWS:
        if row is None:
            L.append("\\addlinespace[2pt]"); continue
        k, lab = row
        if k not in S:
            continue
        o = S[k]; pc = o["pairs_pooled_count"]
        pairs = f"{100 * pc[0] / pc[1]:.0f}\\%" if pc[1] else "--"
        bl = "--" if k == "length|-" else f"{o.get('beats length', '--')}/{nt}"
        bc = "--" if k == "change size|sum" else f"{o.get('beats change size', '--')}/{nt}"
        rc = o.get("rho above change size"); rc = "--" if k == "change size|sum" or not rc else f"{rc[0]}/{rc[1]}"
        aa = "--" if k in CTRL else "{}/{}".format(*above_all(d, k))
        L.append(f"{lab} & {f2(o['auroc'])} & {f2(o['rho'])} & {f2(o['top1'])} & {pairs} & {bl} & {bc} & {rc} & {aa} \\\\")
    return L


def main(out, cnn_p, mlp_p):
    cnn, mlp = json.load(open(cnn_p)), json.load(open(mlp_p))
    np_ = lambda d: d["summary"]["scores"]["IG, data baseline|sum"]["pairs_pooled_count"][1]
    L = [r"\begin{table*}[tbp]", r"\centering\footnotesize\setlength{\tabcolsep}{3pt}",
         r"\caption{Explainers against controls that ignore the model: field length, change size (how far the reference "
         r"moves the field's bytes: the field is replaced by the same field of eight random packets and the absolute byte "
         r"differences are summed or averaged over the field) and the training spread of the field's bytes. Byte models with "
         r"addresses masked; mean of source means. AUROC of used against unused candidates; $\rho$: Spearman correlation "
         r"of the field scores with the excess; top-1: share of runs whose first field has the largest excess; pairs: "
         f"equal-length (used, unused) pairs ordered correctly, counted over all runs ({np_(cnn)} pairs for the CNN, {np_(mlp)} "
         r"for the MLP); $>$length and $>$change size: tasks on which the AUROC is higher; $\rho>$c.s.: runs in which $\rho$ "
         r"is higher than the summed change size's; $\rho>$all: runs in which $\rho$ is higher than that of every control. "
         r"The last three rows of each panel average the byte scores within a field instead of summing them.}",
         r"\label{tab:controls}", r"\begin{adjustbox}{max width=\linewidth}", r"\begin{tabular}{lcccccccc}", r"\toprule",
         r"Scorer & AUROC & $\rho$ & top-1 & pairs & $>$length & $>$change size & $\rho>$c.s. & $\rho>$all \\", r"\midrule"]
    L += panel(cnn, "CNN") + [r"\midrule"] + panel(mlp, "Fully connected model")
    L += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}", r"\end{table*}"]
    open(out, "w").write("\n".join(L) + "\n")
    for d, n in ((cnn, "cnn"), (mlp, "mlp")):
        print(n, {k: above_all(d, k) for k, _ in [r for r in ROWS if r] if k not in CTRL})


if __name__ == "__main__":
    main(*sys.argv[1:4])
