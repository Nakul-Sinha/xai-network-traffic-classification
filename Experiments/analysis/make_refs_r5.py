"""Round 5: reference comparison under the mean and the sum rule, with the equal-count control.
Usage: make_refs_r5.py R5_REAL_JSON TEX_MEAN_DIR TEX_SUM_DIR OUT_TEX
Accuracy, matched and matched-equal-count rows come from r5_analysis; the single-floor row from each
rule's tab_refs.tex (run_rule_pipeline output)."""
import json, os, re, sys
real = json.load(open(sys.argv[1]))["ref_pooled"]
EX = ["Saliency", "SmoothGrad", "IntegratedGradients", "IG, data baseline", "DeepSHAP", "KernelSHAP"]
HEAD = ["Saliency", "SmoothGrad", "IG, zero", "IG, data", "DeepSHAP", "KernelSHAP"]


def floor_row(d):
    for line in open(os.path.join(d, "tab_refs.tex")):
        if line.startswith("Output, single null floor"):
            return [c.strip().rstrip("\\").strip() for c in line.split("&")[1:]]
    raise SystemExit("no single-floor row in " + d)


L = [r"\begin{tabular}{@{}llcccccccc@{}}", r"\toprule",
     "Rule & Reference & used & chance & " + " & ".join(HEAD) + r" \\",
     r" & & fields & of $\FC$ & \multicolumn{6}{c}{$\FC$ / AUROC} \\", r"\midrule"]
for rule, d in (("mean", sys.argv[2]), ("sum", sys.argv[3])):
    g = lambda ref, ex, m: real[f"{rule}|{ref}|{ex}|{m}"]
    for i, (ref, name) in enumerate((("accuracy", r"Accuracy drop $>0.05$"), (None, "Output, single null floor"),
                                     ("matched", "Output, matched control"),
                                     ("matched, equal count", r"Matched, cut to accuracy count"))):
        lab = rule if i == 0 else ""
        if ref is None:
            cells = floor_row(d)
        else:
            cells = [f"{g(ref, 'Saliency', 'n_used'):.1f}", f"{g(ref, 'Saliency', 'chance'):.2f}"] + \
                    [f"{g(ref, e, 'fc'):.2f} / {g(ref, e, 'auroc'):.2f}" for e in EX]
        L.append(f"{lab} & {name} & " + " & ".join(cells) + r" \\")
    L.append(r"\midrule" if rule == "mean" else r"\bottomrule")
L.append(r"\end{tabular}")
open(sys.argv[4], "w").write("\n".join(L) + "\n")
print("\n".join(L))
