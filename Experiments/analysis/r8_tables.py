"""Round 8: LaTeX tables for the model-free controls (r8_controls.py outputs).

Usage (from the Experiments folder):
  python analysis/r8_tables.py MAIN_TABLE_TEX SUPP_TEX CNN.json [MLP.json] [YATC.json]
  R8_CNN_EXTRA=a.tex,b.tex inputs extra files at the end of the CNN part.
Writes the main-text table (CNN and MLP panels) and the supplementary section with the per-task values.
"""
import json, os, sys
import numpy as np

TN = {"iscx2": "ISCX 2", "iscx_vpn_apps": "ISCX VPN apps", "iscx_nonvpn_apps": "ISCX non-VPN apps", "ustc2": "USTC 2",
      "ustc_malware": "USTC malware", "ustc_all": "USTC 18", "vnat_apps": "VNAT apps"}
MAIN = [("length|-", "Length (control)"), ("change size|sum", "Change size, sum (control)"),
        ("change size|mean", "Change size, mean (control)"), ("spread|sum", "Spread, sum (control)"),
        ("Saliency|mean", "Saliency, mean"), ("Saliency|sum", "Saliency, sum"),
        ("Saliency x spread|mean", "Saliency $\\times$ spread, mean"), ("Saliency x spread|sum", "Saliency $\\times$ spread, sum"),
        ("IntegratedGradients|sum", "IG (zero baseline), sum"), ("IG, data baseline|sum", "IG (data baseline), sum"),
        ("DeepSHAP|sum", "DeepSHAP, sum"), ("KernelSHAP|sum", "KernelSHAP, sum"), ("LIME|sum", "LIME, sum"),
        ("Occlusion|-", "Occlusion")]
CTRL = {"length|-", "change size|sum", "change size|mean", "spread|sum", "spread|mean"}
CUTS = ("0.02", "0.05", "0.1", "0.2")


def f2(x):
    return "--" if x is None or x != x else f"{x:.2f}"


def load(p):
    return json.load(open(p)) if p else None


def panel(d, name, n_tasks, n_runs):
    S = d["summary"]["scores"]
    L = [f"\\multicolumn{{8}}{{l}}{{\\emph{{{name}}}}} \\\\"]
    for k, lab in MAIN:
        if k not in S:
            continue
        o = S[k]; pc = o["pairs_pooled_count"]
        pairs = f"{100 * pc[0] / pc[1]:.0f}\\%" if pc[1] else "--"
        ctl = k in CTRL
        bl = "--" if k == "length|-" else f"{o.get('beats length', '--')}/{n_tasks}"
        bc = "--" if k in ("change size|sum",) else f"{o.get('beats change size', '--')}/{n_tasks}"
        rc = o.get("rho above change size"); rc = "--" if k == "change size|sum" or not rc else f"{rc[0]}/{rc[1]}"
        L.append(f"{lab} & {f2(o['auroc'])} & {f2(o['rho'])} & {f2(o['top1'])} & {pairs} & {bl} & {bc} & {rc} \\\\")
        if k == "spread|sum":
            L.append("\\addlinespace[2pt]")
    return L


def main_table(out, cnn, mlp):
    def npairs(d):
        return d["summary"]["scores"]["IG, data baseline|sum"]["pairs_pooled_count"][1]
    nt_c, nr_c = len(cnn["summary"]["tasks"]), len(cnn["runs"])
    L = [r"\begin{table}[tbp]", r"\centering\footnotesize\setlength{\tabcolsep}{3pt}",
         r"\caption{Explainers against two controls that ignore the model: field length and change size (how far the reference "
         r"moves the field's bytes: the field is replaced by the same field of eight random packets and the absolute byte "
         r"differences are summed over the field), and against the training spread of the field's bytes. Byte models with "
         r"addresses masked; mean of source means. AUROC of used against unused candidates; $\rho$: Spearman correlation "
         r"of the field scores with the excess; top-1: share of runs whose first field has the largest excess; pairs: "
         f"equal-length (used, unused) pairs ordered correctly, counted over all runs ({npairs(cnn)} pairs for the CNN"
         + (f", {npairs(mlp)} for the MLP" if mlp else "") + r"); $>$length and $>$change size: tasks on which the AUROC "
         r"is higher; $\rho>$c.s.: runs in which $\rho$ is higher than the change size's.}",
         r"\label{tab:controls}", r"\begin{adjustbox}{max width=\linewidth}", r"\begin{tabular}{lccccccc}", r"\toprule",
         r"Scorer & AUROC & $\rho$ & top-1 & pairs & $>$length & $>$change size & $\rho>$c.s. \\", r"\midrule"]
    L += panel(cnn, f"CNN: {nt_c} tasks, {nr_c} runs", nt_c, nr_c)
    if mlp:
        nt_m, nr_m = len(mlp["summary"]["tasks"]), len(mlp["runs"])
        L += [r"\midrule"] + panel(mlp, f"Fully connected model: {nt_m} tasks, {nr_m} runs", nt_m, nr_m)
    L += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}", r"\end{table}"]
    open(out, "w").write("\n".join(L) + "\n")


def per_task(d, keys, q):
    S = d["summary"]["scores"]; tasks = d["summary"]["tasks"]
    L = [r"\begin{tabular}{l" + "c" * len(tasks) + "c}", r"\toprule",
         "Scorer & " + " & ".join(TN[t] for t in tasks) + r" & pooled \\", r"\midrule"]
    for k, lab in keys:
        if k in S:
            L.append(lab + " & " + " & ".join(f2(S[k][q + "_task"][t]) for t in tasks) + f" & {f2(S[k][q])} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return L


def supp(out, cnn, mlp, yatc, extra_cnn=()):
    L = [r"\section{Controls that ignore the model, and saliency multiplied by spread}",
         "Computed by \\texttt{analysis/r8\\_controls.py} from the saved byte scores of every run (the CNN of the main text, the fully "
         "connected model of Section~S20 and YaTC), with the run's sample rebuilt from the prep cache and checked against the saved "
         "region maps (the same sample in every run). \\emph{Length}: the field's bytes in the window, averaged over the audited packets. "
         "\\emph{Change size}: the field's bytes in each audited packet are replaced by the same field of eight packets drawn from "
         "all packets that carry it, and the absolute byte differences (inputs scaled as the model sees them) are averaged over the "
         "draws and summed (or averaged) over the field. \\emph{Spread}: the standard deviation of each input byte over the training "
         "packets, summed (or averaged) over the field. \\emph{Saliency $\\times$ spread}: the per-byte saliency multiplied by its "
         "byte's training spread, pooled like every other explainer. $\\rho$ is Spearman's correlation of the field scores with "
         "the excess over the candidates of a run. The necessity cuts are those of the main text: a candidate is used if its excess exceeds three standard errors and 2, 5, 10 or 20\\% of the largest excess.\n"]
    keys = [(k, lab) for k, lab in MAIN] + [("Saliency|signed_sum", "Saliency, $|\\Sigma|$"),
                                             ("Saliency x spread|signed_sum", "Saliency $\\times$ spread, $|\\Sigma|$"),
                                             ("IG, data baseline|signed_sum", "IG (data baseline), $|\\Sigma|$")]
    for name, d in (("CNN", cnn), ("Fully connected model", mlp), ("YaTC", yatc)):
        if not d:
            continue
        S = d["summary"]
        L += [f"\\subsection*{{{name}}}",
              f"Runs per task: " + ", ".join(f"{TN[t]} {n}" for t, n in S["runs"].items()) + ". Unused candidates per run: "
              + ", ".join(f"{TN[t]} {v:.1f}" for t, v in S["n_unused"].items()) + ".\n"]
        for q, cap in (("auroc", "AUROC"), ("rho", "Spearman correlation with the excess")):
            # heading on its own line, table scaled to the text width (round 9: tables ran off the page)
            # kept with its heading in a minipage, so a heading never ends a page
            L += [r"\par\medskip\noindent\begin{minipage}{\linewidth}", f"\\textbf{{{cap}}}\\par\\smallskip\\noindent",
                  r"\begingroup\footnotesize\setlength{\tabcolsep}{2.5pt}",
                  r"\begin{adjustbox}{max width=\linewidth}"] + per_task(d, keys, q) + [r"\end{adjustbox}", r"\endgroup",
                  r"\end{minipage}\par\medskip", ""]
        L += [r"\par\medskip\noindent\begin{minipage}{\linewidth}", "\\textbf{Necessity cuts} AUROC at the cuts 2/5/10/20\\% and the number of tasks on which it exceeds the change "
              "size's (sum) at that cut.\\par\\noindent", r"\begingroup\footnotesize", r"\begin{adjustbox}{max width=\linewidth}",
              r"\begin{tabular}{lcc}", r"\toprule",
              r"Scorer & AUROC at 2/5/10/20\% & $>$change size at 2/5/10/20\% \\", r"\midrule"]
        for k, lab in keys:
            if k in S["scores"]:
                o = S["scores"][k]
                L.append(lab + " & " + " / ".join(f2(o[f"auroc@{c}"]) for c in CUTS) + " & "
                         + " / ".join(str(o.get(f"beats change size@{c}", "--")) for c in CUTS) + r" \\")
        L += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}", r"\endgroup", r"\end{minipage}\par\medskip", ""]
        if name == "CNN" and extra_cnn:
            L += [f"\\input{{{x}}}" for x in extra_cnn] + [""]
        if name == "YaTC" and "pad_share" in S:
            ps = S["pad_share"]
            L.append("\\paragraph{Padding} Share of the input bytes that are padding, and share of each explainer's absolute byte "
                     "scores that falls on padding (no pooling rule counts padding, which is not a field): "
                     + "; ".join(f"{TN[t]}: bytes {v['bytes']:.2f}, " + ", ".join(f"{e} {x:.2f}" for e, x in v.items() if e != 'bytes')
                                 for t, v in ps.items()) + ".\n")
    open(out, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    mt, st = sys.argv[1], sys.argv[2]
    cnn, mlp, yatc = (load(sys.argv[i]) if len(sys.argv) > i else None for i in (3, 4, 5))
    main_table(mt, cnn, mlp)
    # optional LaTeX files to \\input after the CNN cuts, comma-separated (round 9: length cuts table, top-field ranks)
    extra = [x for x in os.environ.get("R8_CNN_EXTRA", "").split(",") if x]
    supp(st, cnn, mlp, yatc, extra)
    print(mt, st)
