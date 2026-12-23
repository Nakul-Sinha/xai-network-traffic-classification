"""Generate supplementary.tex (version 2) from the result files. Re-run whenever results change."""
import glob, json, os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import results_lib as RL

OUT = "/home/user/ms/v2/supplementary.tex"
R = RL.ROOT


def esc(s):
    return str(s).replace("_", r"\_").replace("&", r"\&").replace("%", r"\%")


def fmt(x, nd=2):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    return f"{x:.{nd}f}"


def ms(v):
    v = np.asarray([x for x in v if x is not None and not np.isnan(x)], dtype=float)
    if len(v) == 0:
        return "--"
    return fmt(v.mean()) + (r" $\pm$ " + fmt(v.std(ddof=1)) if len(v) > 1 else "")


def seed_table(df, caption, label):
    """Per-seed false confidence (output-level reference) for every setting x model x explainer."""
    seeds = sorted(df.seed.unique())
    cols = "ll" + "c" * len(seeds) + "cc"
    out = [r"\begin{longtable}{@{}" + cols + "@{}}",
           r"\caption{" + caption + r"}\label{" + label + r"}\\",
           r"\toprule",
           "Setting & Model / explainer & " + " & ".join(f"s{s}" for s in seeds) + r" & mean & AUROC \\",
           r"\midrule\endhead"]
    for (setting, variant), g in df.groupby(["setting", "variant"], sort=False):
        first = True
        for (model, ex), h in g.groupby(["model", "explainer"], sort=False):
            vals = {int(s): v for s, v in zip(h.seed, h.fc)}
            name = esc(setting) + ("" if variant in ("ip", "binary", "flows") else f" ({esc(variant)})")
            out.append((name if first else "") + f" & {model.upper()} / {esc(ex)} & " +
                       " & ".join(fmt(vals.get(s)) for s in seeds) + f" & {ms(h.fc.values)} & {ms(h.auroc.values)}" + r" \\")
            first = False
        out.append(r"\midrule")
    out[-1] = r"\bottomrule"
    out.append(r"\end{longtable}")
    return "\n".join(out)


def acc_table(df, caption, label):
    g = df.groupby(["group", "setting", "variant", "model"], sort=False)
    out = [r"\begin{longtable}{@{}llllcc@{}}", r"\caption{" + caption + r"}\label{" + label + r"}\\", r"\toprule",
           r"Group & Setting & Variant & Model & Accuracy & necessary / redundant fields \\", r"\midrule\endhead"]
    for (grp, setting, variant, model), h in g:
        h1 = h.drop_duplicates("seed")
        out.append(f"{esc(grp)} & {esc(setting)} & {esc(variant)} & {model.upper()} & {ms(h1.acc.values)} & "
                   f"{fmt(h1.n_nec.mean(), 1)} / {fmt(h1.n_red.mean(), 1)}" + r" \\")
    out += [r"\bottomrule", r"\end{longtable}"]
    return "\n".join(out)


def label_table(pattern, fam, caption, label):
    """Mean Nout per field across seeds and how often each field is labelled necessary / redundant."""
    files = sorted(glob.glob(os.path.join(R, pattern)))
    if not files:
        return ""
    by_task = {}
    for f in files:
        r = json.load(open(f))
        if fam not in r:
            continue
        key = RL.TASK_NAMES.get(r.get("task"), r.get("task")) + (f" ({r['variant']})" if "variant" in r else "")
        by_task.setdefault(key, []).append(r[fam]["gt"])
    out = [r"\begin{longtable}{@{}llccc@{}}", r"\caption{" + caption + r"}\label{" + label + r"}\\", r"\toprule",
           r"Task & Field & $N_{\mathrm{out}}$ (mean $\pm$ s.d.) & necessary & redundant \\", r"\midrule\endhead"]
    for task, gts in by_task.items():
        fields = gts[0]["fields"]
        first = True
        for f in fields:
            v = [g["summary"][f]["Nout"] for g in gts]
            nn = sum(g["labels"][f] == "necessary" for g in gts)
            nr = sum(g["labels"][f] == "redundant" for g in gts)
            out.append((esc(task) if first else "") + f" & \\texttt{{{esc(f)}}} & {ms(v)} & {nn}/{len(gts)} & {nr}/{len(gts)}" + r" \\")
            first = False
        out.append(r"\midrule")
    out[-1] = r"\bottomrule"
    out.append(r"\end{longtable}")
    return "\n".join(out)


def ood_real_table():
    files = sorted(glob.glob(os.path.join(R, "ood_real", "ood_real_*_seed*.json")))
    if not files:
        return ""
    recs = [json.load(open(f)) for f in files]
    tasks = list(dict.fromkeys(r["task"] for r in recs))
    ops = list(recs[0]["ops"])
    fields = recs[0]["fields"]
    out = []
    for t in tasks:
        rs = [r for r in recs if r["task"] == t]
        out += [r"\begin{longtable}{@{}l" + "c" * len(ops) + "@{}}",
                r"\caption{Per-field OOD AUC (validity in parentheses) of each operator on " + esc(RL.TASK_NAMES[t]) +
                r", mean over " + str(len(rs)) + r" seeds.}\\", r"\toprule",
                "Field & " + " & ".join(esc(o) for o in ops) + r" \\", r"\midrule\endhead"]
        for f in fields:
            cells = []
            for o in ops:
                a = np.mean([r["ops"][o][f]["ood_auc"] for r in rs]); v = np.mean([r["ops"][o][f]["validity"] for r in rs])
                cells.append(f"{a:.2f} ({v:.2f})")
            out.append(f"\\texttt{{{esc(f)}}} & " + " & ".join(cells) + r" \\")
        out += [r"\bottomrule", r"\end{longtable}", ""]
    return "\n".join(out)


def refop_table():
    files = sorted(glob.glob(os.path.join(R, "refop_real", "refop_real_*_seed*.json")))
    if not files:
        return ""
    rows = []
    for f in files:
        r = json.load(open(f))
        for op, d in r["ops"].items():
            for m, b in d.items():
                nn = sum(l == "necessary" for l in b["labels"].values())
                for ex, a in b["audit"].items():
                    rows.append({"task": RL.TASK_NAMES[r["task"]], "op": op, "model": m, "explainer": ex,
                                 "fc": a["fc_strict"], "nn": nn, "seed": r["seed"]})
    df = pd.DataFrame(rows)
    # The CNN on the USTC malware task did not retrain bit-identically on the CPU kernel, so its prior attributions
    # do not belong to the model whose responses were measured: leave those cells out.
    bad = {(RL.TASK_NAMES[json.load(open(f))["task"]], m) for f in files
           for m, same in json.load(open(f))["models_identical"].items() if not same}
    df = df[[(t, m) not in bad for t, m in zip(df.task, df.model)]]
    ops = list(dict.fromkeys(df.op))
    out = [r"\begin{longtable}{@{}ll" + "c" * len(ops) + "@{}}",
           r"\caption{Strict false confidence (named fields that are not individually necessary) when the real-packet reference is built with each operator; mean over three seeds. Models are retrained and checked to be identical to the audited ones; the byte CNN on the USTC malware task was not reproduced bit for bit and is left out.}\label{tab:s-refop}\\",
           r"\toprule", "Task & Model / explainer & " + " & ".join(esc(o) for o in ops) + r" \\", r"\midrule\endhead"]
    for task, g in df.groupby("task", sort=False):
        first = True
        for (m, ex), h in g.groupby(["model", "explainer"], sort=False):
            cells = [fmt(h[h.op == o].fc.mean()) for o in ops]
            out.append((esc(task) if first else "") + f" & {m.upper()} / {esc(ex)} & " + " & ".join(cells) + r" \\")
            first = False
        out.append(r"\midrule")
    out[-1] = r"\bottomrule"
    out.append(r"\end{longtable}")
    return "\n".join(out)


def stats_section():
    p = os.path.join(R, "stats", "stats.json")
    if not os.path.exists(p):
        return ""
    s = json.load(open(p))
    out = [r"\begin{longtable}{@{}lllccccccc@{}}",
           r"\caption{Paired Wilcoxon signed-rank tests of false confidence between explainers, over runs with the same task, seed and model; $p_{\mathrm{H}}$ is Holm-adjusted over the whole table.}\label{tab:s-wilcoxon}\\",
           r"\toprule", r"Scope & A & B & $n$ & mean A & mean B & A$>$B & B$>$A & $p$ & $p_{\mathrm{H}}$ \\", r"\midrule\endhead"]
    for t in s["wilcoxon"]:
        out.append(f"{esc(t['scope'])} ({t['model'].upper()}) & {esc(t['a'])} & {esc(t['b'])} & {t['n']} & {t['mean_a']:.2f} & "
                   f"{t['mean_b']:.2f} & {t['a_greater']} & {t['b_greater']} & {t['p']:.2g} & {t['p_holm']:.2g}" + r" \\")
    out += [r"\bottomrule", r"\end{longtable}", ""]
    for t in s["acc_vs_out"]:
        out.append(f"Accuracy-based against output-level reference ({esc(t['scope'])}, all explainers, {t['n']} paired runs): "
                   f"mean false confidence {t['mean_acc']:.2f} against {t['mean_out']:.2f}; the accuracy-based value is higher in "
                   f"{t['acc_greater']} runs and lower in {t['out_greater']} (Wilcoxon $p={t['p']:.1e}$).\n")
    out += [r"\begin{longtable}{@{}lllcccc|cccc@{}}",
            r"\caption{Sensitivity of false confidence (mean over runs) to the naming threshold (left; necessity rule $k=3$, 5\%) and to the necessity rule (right; threshold 20\%): $k$ standard errors and the minimum share of the largest excess.}\label{tab:s-sens}\\",
            r"\toprule", r"Data & Model & Explainer & 10\% & 20\% & 30\% & 50\% & $k=2$ & $k=4$ & 2\% & 10\% \\", r"\midrule\endhead"]
    for d in s.get("sensitivity", []):
        bt, br = d["by_threshold"], d["by_rule"]
        out.append(f"{esc(d['scope'])} & {d['model'].upper()} & {esc(d['explainer'])} & " +
                   " & ".join(f"{bt[t]:.2f}" for t in ("0.1", "0.2", "0.3", "0.5")) + " & " +
                   " & ".join(f"{br[k]:.2f}" for k in ("k=2.0,rel=0.05", "k=4.0,rel=0.05", "k=3.0,rel=0.02", "k=3.0,rel=0.1")) + r" \\")
    out += [r"\bottomrule", r"\end{longtable}", ""]
    widths = [v["hi"] - v["lo"] for d in s["bootstrap"].values() for v in d.values()]
    out.append(f"\nPacket bootstrap (1000 resamples of the reference packets, labels fixed): the median width of the 95\\% "
               f"interval of false confidence is {np.median(widths):.2f} (90th percentile {np.percentile(widths, 90):.2f}) "
               f"over {len(widths)} run-explainer pairs, so the spread across seeds reported in the main text comes from "
               f"training, not from the choice of reference packets.\n")
    return "\n".join(out)


STATIC_HEAD = r"""\documentclass[11pt]{article}
\usepackage[margin=2.2cm]{geometry}
\usepackage{booktabs,longtable,amsmath,amssymb,hyperref,etoolbox}
\AtBeginEnvironment{longtable}{\footnotesize}
\setlength{\tabcolsep}{3.5pt}
\renewcommand{\thetable}{S\arabic{table}}
\renewcommand{\thesection}{S\arabic{section}}
\title{Supplementary material for\\``Do explanations of network traffic classifiers point at what the model uses? A protocol-valid interventional audit''}
\date{}
\begin{document}
\maketitle
All numbers in this document are generated from the per-run result files released with the code; the
script that builds it is \texttt{scripts/make\_supplementary.py}.
"""

STATIC_METHODS = r"""
\section{Fields, operators and the reference}
\paragraph{Intervenable fields.} \texttt{ip.tos}, \texttt{ip.id}, \texttt{ip.flags}, \texttt{ip.ttl}, \texttt{ip.src},
\texttt{ip.dst}, \texttt{tcp.sport}, \texttt{tcp.dport}, \texttt{tcp.seq}, \texttt{tcp.ack}, \texttt{tcp.flags},
\texttt{tcp.window}, the TCP timestamp value (\texttt{tcp.ts}) and the payload. Dependent fields (IP total length,
IP checksum, protocol, TCP data offset, TCP checksum) are recomputed after every intervention. Each real packet has
its own byte-to-region map that follows its IHL and TCP data offset; the timestamp option is its own region and
other options and padding are separate non-intervenable regions.

\paragraph{Operators.} \emph{PacketDO} draws the new value from the pooled, class-agnostic empirical distribution
of the field and rebuilds the packet. \emph{Zero mask} zeroes the field's bytes without recomputation.
\emph{Zero, fixed} and \emph{mean, fixed} set the field to zero or to its mean (mode for categorical fields) and
rebuild. \emph{kNN-conditional} draws the value from one of the 25 nearest packets in parsed-feature space with the
intervened fields' own features removed. \emph{Same-flow donor} draws the value from another packet of the same flow.
For YaTC, which classifies flows, \emph{flow-level PacketDO} copies the field from a donor flow drawn from the pooled
set, packet by packet, falling back to the packet-level marginal when the donor packet lacks the field.

\paragraph{Reference.} $N_{\mathrm{out}}(F)$ is the mean absolute change of the predicted-class probability under
$do(F)$ over the reference packets, averaged over five draws with a standard error. A field is \emph{necessary} if
$N_{\mathrm{out}}(F)$ exceeds the largest response among null fields (fields the model cannot see) by more than three
combined standard errors and by at least 5\% of the largest excess; \emph{redundant} if it is not necessary but
belongs to a minimal sufficient set or is super-additive with another non-necessary field in the pair test; and
\emph{unused} otherwise. False confidence is the share of named fields (mean $|$attribution$|$ at least 20\% of the
maximum) that are unused.

\section{Models and explainer settings}
\begin{longtable}{@{}p{0.27\linewidth}p{0.68\linewidth}@{}}
\toprule
Component & Setting \\
\midrule\endhead
Byte CNN (synthetic) & two 1-D convolutions (32, 64 channels, kernel 3), max pooling, two-layer head; full-batch Adam, learning rate $10^{-3}$, 40 steps (400 for XOR and four-class) \\
Byte CNN (real) & same architecture on the first 80 bytes of the IP packet; Adam, learning rate $10^{-3}$, batch 256, 20 epochs \\
Random forest & 200 trees, depth 12 (packets); 100 trees, depth 20, minimum leaf 20 (flows) \\
XGBoost & 200 trees, depth 6, learning rate 0.1, subsample 0.9, histogram method (packets); depth 8 (flows) \\
ET-BERT & released pre-trained model; AdamW, learning rate $2\times10^{-5}$, batch 32, weight decay 0.01; 3 epochs on every task, and 10 epochs on the two USTC tasks as a training-length check \\
YaTC & released pre-trained encoder, re-implemented in current PyTorch; authors' fine-tuning recipe: AdamW with layer-wise decay 0.75, base learning rate $2\times10^{-3}$ at batch 64, weight decay 0.05, label smoothing 0.1, drop path 0.1, 200 epochs with 20 warm-up epochs and cosine decay \\
Saliency & gradient of the predicted-class logit \\
Integrated Gradients & 32 steps from the all-zero input \\
IG, data baseline & expected gradients: 32 baselines drawn from training inputs, one random interpolation point each \\
Grad $\times$ Input & gradient times input (times the difference from the all-zero-byte input for YaTC) \\
SmoothGrad & 25 noisy copies, Gaussian noise $\sigma=0.15$ on inputs scaled to $[0,1]$ \\
DeepSHAP & SHAP DeepExplainer, 100 training inputs as background, 200 explained packets \\
Occlusion & zero the field's bytes (no recomputation), absolute change of the predicted-class probability \\
Attention & last-layer attention from the classification token, averaged over heads (ET-BERT); last packet-stage block, packet classification token to patches (YaTC) \\
Impurity / gain & scikit-learn and XGBoost global importances \\
TreeSHAP & path-dependent and interventional (100 training rows as background), 200 explained packets \\
KernelSHAP & SHAP KernelExplainer, k-means background of 10 training inputs, \texttt{nsamples="auto"}, 100 explained inputs \\
LIME & lime\_tabular, 100 explained inputs; continuous bytes, 1000 samples (byte CNN); quartile discretisation, 5000 samples (trees) \\
\bottomrule
\end{longtable}
"""


def main():
    df = RL.load()
    # synthetic_x and real_x re-run every earlier synthetic and real cell (same seeds) with the additional
    # explainers, so the earlier groups are superseded and would only duplicate rows.
    df = df[~df.group.isin(["synthetic", "real"])]
    parts = [STATIC_HEAD, STATIC_METHODS]
    parts.append(r"\section{Model accuracy and reference size}")
    parts.append(acc_table(df, "Test accuracy (mean $\\pm$ s.d. over seeds) and the mean number of necessary and redundant fields per run.", "tab:s-acc"))
    parts.append(r"\section{Reference labels}")
    parts.append(label_table("real_x/real_v2x_*_ip_seed*.json", "cnn", "Byte CNN on real packets (addresses masked): output-level necessity and labels per field.", "tab:s-lab-cnn"))
    parts.append(label_table("real_x/real_v2x_*_ip_seed*.json", "rf", "Random forest on real packets (addresses masked).", "tab:s-lab-rf"))
    parts.append(label_table("real_x/real_v2x_*_ip_seed*.json", "xgb", "XGBoost on real packets (addresses masked).", "tab:s-lab-xgb"))
    parts.append(label_table("real_x/real_v2x_*_none_seed*.json", "cnn", "Byte CNN on real packets with addresses visible (unmasked ablation).", "tab:s-lab-cnn-none"))
    parts.append(label_table("etbert_relabel/etbert_v2_*.json", "etbert", "ET-BERT, 3 fine-tuning epochs.", "tab:s-lab-etbert"))
    parts.append(label_table("etbert_long/etbert_v2_*.json", "etbert", "ET-BERT on USTC, 10 fine-tuning epochs.", "tab:s-lab-etbert-long"))
    parts.append(label_table("yatc/yatc_v2_*.json", "yatc", "YaTC (flow-level reference).", "tab:s-lab-yatc"))
    parts.append(r"\section{Per-seed audit results}")
    groups = [("synthetic_x", "Synthetic binary benchmark: false confidence per seed, all explainers."),
              ("xor", "Synthetic XOR task."), ("4class", "Synthetic four-class task."),
              ("real_x", "Real packet captures, all explainers: four tasks with addresses masked, the twenty-class USTC task, and the unmasked ablation (none)."),
              ("etbert", "ET-BERT."), ("etbert_long", "ET-BERT on USTC, 10 fine-tuning epochs."),
              ("yatc", "YaTC."), ("flow", "CIC-IDS2017 flow features.")]
    for i, (g, cap) in enumerate(groups):
        d = df[df.group == g]
        if len(d):
            parts.append(seed_table(d, cap + " AUROC separates used from unused fields.", f"tab:s-seed-{i}"))
    parts.append(r"\section{Operators on real packets}")
    parts.append(ood_real_table())
    parts.append(refop_table())
    parts.append(r"\section{Statistical tests}")
    parts.append(stats_section())
    parts.append(r"""\section{Reproducibility}
Every run was executed on Kaggle (CPU kernels with four vCPUs; GPU kernels with two NVIDIA T4 for ET-BERT and YaTC)
from a single code snapshot with pinned versions (PyTorch 2.6.0 on CPU, scikit-learn 1.5.2, SHAP 0.52.0,
XGBoost 2.1.4, LIME 0.2.0.1, Scapy 2.7.0). Each run writes a JSON file with its configuration, reference and audit,
and an NPZ file with every attribution and the per-packet responses, from which every table here is rebuilt.
\end{document}""")
    open(OUT, "w").write("\n\n".join(p for p in parts if p))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
