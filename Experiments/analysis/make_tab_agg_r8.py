"""Round 8: tab_agg body = round-5 body + saliency x spread (masked CNN) + YaTC block, from r8_controls outputs.
Usage: make_tab_agg_r8.py V5_BODY R8_CNN.json R8_YATC.json OUT"""
import json, sys
v5, cnn, yatc, out = sys.argv[1:5]
C = json.load(open(cnn))["summary"]["scores"]; Y = json.load(open(yatc))["summary"]["scores"]
RULES = ("mean", "sum", "max", "l2", "signed_sum")
def row(S, ex, lab, first=""):
    vals = [S.get(f"{ex}|{r}", {}).get("auroc", float("nan")) for r in RULES]
    conc = S.get(f"{ex}|sum", {}).get("pairs_source_mean", float("nan"))
    f = lambda x: "--" if x != x else f"{x:.2f}"
    return f"{first} & {lab} & " + " & ".join(f(v) for v in vals) + f" & {f(conc)} \\\\"
s = open(v5).read()
anchor = " & \\emph{length only} & \\multicolumn{5}{c}{0.87} & -- \\\\"
assert s.count(anchor) == 1
s = s.replace(anchor, row(C, "Saliency x spread", "Saliency\\,$\\times$\\,spread") + "\n" + anchor)
yl = Y["length|-"]["auroc"]
block = ["\\midrule"] + [row(Y, ex, lab, "YaTC" if i == 0 else "") for i, (ex, lab) in enumerate(
    [("Attention", "Attention"), ("Saliency", "Saliency"), ("Saliency x spread", "Saliency\\,$\\times$\\,spread"),
     ("IntegratedGradients", "IG (zero)"), ("Grad x Input", "Grad\\,$\\times$\\,Input"), ("IG, data baseline", "IG (data)")])]
block.append(f" & \\emph{{length only}} & \\multicolumn{{5}}{{c}}{{{yl:.2f}}} & -- \\\\")
s = s.replace("\\bottomrule", "\n".join(block) + "\n\\bottomrule")
open(out, "w").write(s)
print(s)
