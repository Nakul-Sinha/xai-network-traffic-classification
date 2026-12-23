"""Round 11: Supplementary Section S25 (field ordering against references rebuilt with every operator), from the
JSON of analysis/r11_checks.py run on the dumped field scores of the seven older tasks and ITC-Net-blend-60.

Usage (from the Experiments folder): python analysis/r11_refop_tex.py CHECKS.json OUT.tex
"""
import json, sys

R = json.load(open(sys.argv[1]))["refop"]
OPN = [("packetdo", "\\textsc{PacketDO}"), ("cond_group", "same-flow"), ("cond_knn", "kNN-conditional"),
       ("mean_fix", "mean, fixed"), ("zero_fix", "zero"), ("zero_mask", "zero mask")]
CTRL = ["length|-", "change size|sum", "change size|mean", "spread|sum", "spread|mean"]
DB = ["IG, data baseline", "DeepSHAP", "KernelSHAP"]


def rng(vals):
    lo, hi = min(vals), max(vals)
    return f"{lo:.2f}" if f"{lo:.2f}" == f"{hi:.2f}" else f"{lo:.2f}--{hi:.2f}"


def best_ctrl(op, grp):
    return max(R[c][op][grp] for c in CTRL)


def cnt(op, rule, grp):
    v = [R[f"{e}|{rule}"][op][f"above_all_{grp}"] for e in DB]
    lo, hi = min(x[0] for x in v), max(x[0] for x in v)
    return (f"{lo}" if lo == hi else f"{lo}--{hi}") + f"/{v[0][1]}"


n_old = R["IG, data baseline|sum"]["packetdo"]["runs_older"]; tasks = R["IG, data baseline|sum"]["packetdo"]["tasks_older"]
L = [r"\section{Field ordering against references rebuilt with other operators}", "",
     r"The data-baseline methods, like \textsc{PacketDO}, replace a field by values seen in the data, so part of their "
     r"agreement with the reference is expected. To see how much, we rebuilt the reference of the address-masked CNN with each "
     r"of the six operators (the runs with seeds 0--2: %d runs on the seven older tasks and 3 on ITC-Net-blend-60; the same "
     r"models and evaluation packets) and scored the same field scores against each. The same-flow and kNN-conditional "
     r"operators draw the replacement from other distributions than the methods' random data baselines. Field scores of the "
     r"controls and explainers come from \texttt{analysis/r8\_controls.py} with \texttt{R8\_DUMP=1} (Kaggle kernel "
     r"\texttt{packetdo-v11-refop} for the older tasks); \texttt{analysis/r11\_checks.py} scores them. Values are Spearman "
     r"correlations with each reference's excess, mean of source means; ``best control'' is the largest of the five controls; "
     r"$>$all counts the runs in which a method's correlation exceeds that of every control (range over the three methods)." % n_old, "",
     r"\begin{table}[h]\centering\footnotesize", r"\caption{Data-baseline Integrated Gradients, DeepSHAP and KernelSHAP (range over the three) against the reference rebuilt with each operator, by pooling rule: Spearman correlation with the excess, the best control, and runs above every control. Older: seven tasks from ISCX, USTC and VNAT; ITC: ITC-Net-blend-60.}",
     r"\label{tab:refoporder}", r"\begin{adjustbox}{max width=\linewidth}", r"\begin{tabular}{llcccccc}", r"\toprule",
     r" & & \multicolumn{3}{c}{Older (%d runs)} & \multicolumn{3}{c}{ITC (3 runs)} \\" % n_old,
     r"\cmidrule(lr){3-5}\cmidrule(lr){6-8}",
     r"Reference & byte scores & methods & best control & $>$all & methods & best control & $>$all \\", r"\midrule"]
for op, lab in OPN:
    for rule, rl in (("sum", "summed"), ("signed_sum", "$|\\Sigma|$"), ("mean", "averaged")):
        mo = rng([R[f"{e}|{rule}"][op]["older"] for e in DB]); mi = rng([R[f"{e}|{rule}"][op]["itc"] for e in DB])
        L.append(f"{lab if rule == 'sum' else ''} & {rl} & {mo} & {best_ctrl(op, 'older'):.2f} & {cnt(op, rule, 'older')} & "
                 f"{mi} & {best_ctrl(op, 'itc'):.2f} & {cnt(op, rule, 'itc')} \\\\")
    if op != OPN[-1][0]:
        L.append(r"\addlinespace[2pt]")
L += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}", r"\end{table}", "",
      r"With summed scores or $|\Sigma|$ the data-baseline methods stay above the best control under the same-flow, "
      r"kNN-conditional and fixed-mean references, on the older sources and on ITC-Net-blend-60, so their agreement with "
      r"\textsc{PacketDO} is not only the shared random replacement. With summed scores, the runs in which they do not beat every control are "
      r"concentrated on a few tasks: with the same-flow reference, USTC 18-class (none of three runs) and USTC malware "
      r"(one of three); with the kNN-conditional reference, ISCX 2-class (one of three) and, for some of the three methods, "
      r"ISCX non-VPN applications and USTC malware (two of three). With averaged scores the kNN-conditional reference ranks "
      r"them below the best control (Table~\ref{tab:refoporder}). Under the zero-valued operators, which give the model values "
      r"it never saw, neither the methods nor the controls order the fields well; the main paper advises against these "
      r"operators.", ""]
# controls per operator (for transparency)
L += [r"\begin{table}[h]\centering\footnotesize", r"\caption{The five controls against the reference rebuilt with each operator (Spearman correlation with the excess; older tasks / ITC-Net-blend-60).}",
      r"\label{tab:refopctrl}", r"\begin{adjustbox}{max width=\linewidth}", r"\begin{tabular}{lccccc}", r"\toprule",
      r"Reference & length & change size, sum & change size, mean & spread, sum & spread, mean \\", r"\midrule"]
for op, lab in OPN:
    L.append(lab + " & " + " & ".join(f"{R[c][op]['older']:.2f} / {R[c][op]['itc']:.2f}" for c in CTRL) + r" \\")
L += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}", r"\end{table}", ""]
open(sys.argv[2], "w").write("\n".join(L) + "\n")
print("\n".join(L))
