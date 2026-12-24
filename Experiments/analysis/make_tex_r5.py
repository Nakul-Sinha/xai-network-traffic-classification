"""Round-5 main-text tables: the byte-combination study.

  tab_rules.tex   masked byte CNN, mean of source means: FC (tasks below chance) and AUROC under the mean
                  and the sum rule, equal-length concordance; chance and length-only rows
  tab_agg.tex     AUROC under all five rules and equal-length concordance for the CNN (masked and
                  unmasked), ET-BERT and YaTC; length-only AUROC per model
  numbers_r5.json values quoted in the text

Usage: python make_tex_r5.py R5_REAL_JSON R5_MODELS_JSON OUT_DIR [R6_LENGTH_JSON]
"""
import json, os, sys
import numpy as np

real = json.load(open(sys.argv[1])); mods = json.load(open(sys.argv[2])); OUT = sys.argv[3]
os.makedirs(OUT, exist_ok=True)
RULES = ["mean", "sum", "max", "l2", "signed_sum"]
RN = {"mean": "mean", "sum": "sum", "max": "max", "l2": "L2", "signed_sum": "$|\\Sigma|$"}
CNN = ["Saliency", "SmoothGrad", "IntegratedGradients", "Grad x Input", "LIME", "DeepSHAP", "IG, data baseline",
       "KernelSHAP", "Occlusion (zero field)"]
SH = {"IntegratedGradients": "IG (zero)", "IG, data baseline": "IG (data)", "Occlusion (zero field)": "Occlusion$^{a}$",
      "Grad x Input": "Grad\\,$\\times$\\,Input"}
SRC = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "ustc2": "USTC", "ustc_malware": "USTC"}
P, T = real["pooled"], real["tasks"]
NUM = {}


def f2(x):
    return "--" if x is None or not np.isfinite(x) else f"{x:.2f}"


def below(mask, rule, ex):
    fc = T.get(f"{mask}|cnn|{rule}|{ex}|fc@0.2", {}); ch = T.get(f"{mask}|cnn|{rule}|{ex}|chance@0.2", {})
    return sum(fc[t] < ch[t] - 1e-9 for t in fc), len(fc)


# ---- tab_rules
LEN = json.load(open(sys.argv[4]))["summary"] if len(sys.argv) > 4 else None
TR = ("mean", "sum", "signed_sum")
L = [r"\begin{table}[t]", r"\centering",
     r"\caption{Address-masked byte CNN, seven tasks from four sources (mean of source means; naming cut 20\%). "
     r"False confidence (FC), the number of tasks on which it is below the chance level, AUROC, and the number of tasks "
     r"on which the AUROC exceeds that of the length-only explainer, when byte scores are averaged within a field (mean), "
     r"summed (sum), or summed with their signs and then taken in absolute value ($|\Sigma|$); and the concordance on "
     r"(used, unused) candidate pairs of equal length (130 pairs, 0--10 per run), which is the same under the mean and "
     r"the sum. $^{a}$Occlusion scores fields directly. The length-only explainer gives every byte the same score and "
     r"sums it within the field, so it knows nothing about the model.}",
     r"\label{tab:rules}", r"\small", r"\setlength{\tabcolsep}{3pt}",
     r"\begin{tabular}{@{}lccccccccccccc@{}}", r"\toprule",
     r" & \multicolumn{4}{c}{mean of bytes} & \multicolumn{4}{c}{sum of bytes} & \multicolumn{4}{c}{$|\Sigma|$ of bytes} & equal-length \\",
     r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}\cmidrule(lr){10-13}",
     r"Explainer & FC & $<$chance & AUROC & $>$length & FC & $<$chance & AUROC & $>$length & FC & $<$chance & AUROC & $>$length & concordance \\", r"\midrule"]
for ex in CNN:
    row = [SH.get(ex, ex)]
    for ru in TR:
        b, n = below("ip", ru, ex)
        mg = (LEN or {}).get("margin", {}).get(f"{ex}|{ru}")
        row += [f2(P.get(f"ip|cnn|{ru}|{ex}|fc@0.2")), f"{b}/{n}", f2(P.get(f"ip|cnn|{ru}|{ex}|auroc@0.2")),
                f"{mg['beats']}/7" if mg else "--"]
        NUM[f"rules|{ru}|{ex}"] = {"fc": P.get(f"ip|cnn|{ru}|{ex}|fc@0.2"), "auroc": P.get(f"ip|cnn|{ru}|{ex}|auroc@0.2"),
                                   "below": b, "n": n, "recall": P.get(f"ip|cnn|{ru}|{ex}|recall@0.2"),
                                   "top1": P.get(f"ip|cnn|{ru}|{ex}|top1"), "auroc_nopay": P.get(f"ip|cnn|{ru}|{ex}|auroc_nopay"),
                                   "pairs_eq": P.get(f"ip|cnn|{ru}|{ex}|pairs_eq"), "beats_length": mg}
    row.append(f2(P.get(f"ip|cnn|sum|{ex}|pairs_eq")))
    L.append(" & ".join(row) + r" \\")
L.append(r"\midrule")
ch = P.get("ip|cnn|mean|Saliency|chance@0.2")
L.append(f"chance & {f2(ch)} & & & & {f2(ch)} & & & & {f2(ch)} & & & & 0.50 \\\\")
if LEN:
    lf, lb, la = LEN["length"]["fc"], LEN["length_below_chance"], LEN["length"]["auroc"]
    cells = f"{f2(lf)} & {lb}/7 & {f2(la)} & --"
    L.append(f"length only & {cells} & {cells} & {cells} & 0.50 \\\\")
else:
    la = real["meta_pooled"].get("ip|length_auroc")
    L.append(f"length only & & & {f2(la)} & & & & {f2(la)} & & & & {f2(la)} & & -- \\\\")
NUM["length_auroc|ip"] = la; NUM["length_auroc|none"] = real["meta_pooled"].get("none|length_auroc")
NUM["chance|ip"] = ch
L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
open(os.path.join(OUT, "tab_rules.tex"), "w").write("\n".join(L) + "\n")
b = "\n".join(L); open(os.path.join(OUT, "tab_rules_body.tex"), "w").write(b[b.index(r"\begin{tabular}"):b.index(r"\end{tabular}") + len(r"\end{tabular}")] + "\n")


# ---- tab_agg
def pooled_model(model, variant, rule, ex, metric):
    by = {}
    for t, s in SRC.items():
        v = mods.get(f"{model}|{t}|{variant}|{rule}|{ex}|{metric}", {}).get("mean")
        if v is not None and np.isfinite(v):
            by.setdefault(s, []).append(v)
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")


L = [r"\begin{table}[t]", r"\centering",
     r"\caption{AUROC under five byte-to-field rules and concordance on equal-length (used, unused) pairs (conc.). "
     r"Byte CNN: mean of source means over seven tasks (masked) or five tasks (unmasked). ET-BERT (header-masked input) "
     r"and YaTC: mean of the two source means over four tasks. $|\Sigma|$: absolute value of the signed sum. Length only: "
     r"a field's score is its number of bytes.}",
     r"\label{tab:agg}", r"\small", r"\setlength{\tabcolsep}{4pt}",
     r"\begin{tabular}{@{}llcccccc@{}}", r"\toprule",
     r"Model & Explainer & " + " & ".join(RN[r] for r in RULES) + r" & conc. \\", r"\midrule"]
for mask, lab in (("ip", "CNN, masked"), ("none", "CNN, unmasked")):
    first = True
    for ex in CNN:
        if ex.startswith("Occlusion"):
            continue
        vals = [P.get(f"{mask}|cnn|{ru}|{ex}|auroc@0.2") for ru in RULES]
        if all(v is None for v in vals):
            continue
        for ru, v in zip(RULES, vals):
            NUM[f"agg|{mask}|cnn|{ru}|{ex}"] = v
        L.append(f"{lab if first else ''} & {SH.get(ex, ex)} & " + " & ".join(f2(v) for v in vals)
                 + f" & {f2(P.get(f'{mask}|cnn|sum|{ex}|pairs_eq'))} \\\\")
        first = False
    la = real["meta_pooled"].get(f"{mask}|length_auroc")
    L.append(f" & \\emph{{length only}} & \\multicolumn{{5}}{{c}}{{{f2(la)}}} & -- \\\\")
    L.append(r"\midrule")
for model, variant, exs, lab in (("etbert", "header_masked", ["Attention", "Saliency", "IntegratedGradients"], "ET-BERT"),
                                 ("yatc", "ip", ["Attention", "Saliency", "Grad x Input", "IntegratedGradients", "IG, data baseline"], "YaTC")):
    first = True
    for ex in exs:
        vals = [pooled_model(model, variant, ru, ex, "auroc") for ru in RULES]
        if not any(np.isfinite(v) for v in vals):
            continue
        for ru, v in zip(RULES, vals):
            NUM[f"agg|{model}|{ru}|{ex}"] = v
        NUM[f"agg|{model}|pairs|{ex}"] = pooled_model(model, variant, "sum", ex, "pairs_eq")
        L.append(f"{lab if first else ''} & {SH.get(ex, ex)} & " + " & ".join(f2(v) for v in vals)
                 + f" & {f2(pooled_model(model, variant, 'sum', ex, 'pairs_eq'))} \\\\")
        first = False
    by = {}
    for t, s in SRC.items():
        v = mods.get(f"{model}|{t}|{variant}|-|-|length_auroc", {}).get("mean")
        if v is not None and np.isfinite(v):
            by.setdefault(s, []).append(v)
    la = float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")
    NUM[f"length_auroc|{model}"] = la
    if not first:
        L.append(f" & \\emph{{length only}} & \\multicolumn{{5}}{{c}}{{{f2(la)}}} & -- \\\\")
        L.append(r"\midrule")
if L[-1] == r"\midrule":
    L.pop()
L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
open(os.path.join(OUT, "tab_agg.tex"), "w").write("\n".join(L) + "\n")
b = "\n".join(L); open(os.path.join(OUT, "tab_agg_body.tex"), "w").write(b[b.index(r"\begin{tabular}"):b.index(r"\end{tabular}") + len(r"\end{tabular}")] + "\n")
# references
for ru in RULES:
    for rn in ("accuracy", "matched", "matched, equal count"):
        for ex in ("Saliency", "IG, data baseline", "DeepSHAP", "KernelSHAP"):
            for m in ("fc", "auroc", "chance", "n_used"):
                v = real["ref_pooled"].get(f"{ru}|{rn}|{ex}|{m}")
                if v is not None:
                    NUM[f"ref|{ru}|{rn}|{ex}|{m}"] = v
json.dump(NUM, open(os.path.join(OUT, "numbers_r5.json"), "w"), indent=1)
print(open(os.path.join(OUT, "tab_rules.tex")).read())
print(open(os.path.join(OUT, "tab_agg.tex")).read())
