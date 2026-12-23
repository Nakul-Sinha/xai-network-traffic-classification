"""Build the round-4 supplementary (supplementary.tex) from the result summaries.
Usage: python make_supplementary_v4.py RESULTS_DIR OUT_TEX"""
import json, os, re, sys, glob
from collections import defaultdict, Counter
import numpy as np

R, OUT = sys.argv[1], sys.argv[2]
ST = os.path.join(R, "stats")

def esc(t):
    t = t.replace("\\", "\\textbackslash{}")
    for a, b in (("_", "\\_"), ("%", "\\%"), ("&", "\\&"), ("#", "\\#"), ("~", "\\textasciitilde{}")):
        t = t.replace(a, b)
    t = t.replace("<", "$<$").replace(">", "$>$").replace("≥", "$\\geq$").replace("−", "$-$")
    return t

def md_tables(path, skip_headings=()):
    """Convert the markdown file's headings, bullet lines, prose and pipe tables to LaTeX."""
    out, rows = [], []
    def flush():
        nonlocal rows
        if not rows:
            return
        hdr = rows[0]; body = [r for r in rows[2:]]
        n = len(hdr)
        if n >= 8:  # wide tables: short explainer names
            short = {"Occlusion (zero field)": "Occlusion", "IntegratedGradients": "IG zero", "IG, data baseline": "IG data",
                     "Grad x Input": "Grad x Inp.", "Saliency (FC/recall/AUROC)": "Saliency"}
            hdr = [short.get(c, c) for c in hdr]
        out.append("\\begin{longtable}{@{}" + "l" * n + "@{}}\\toprule")
        out.append(" & ".join(esc(c) for c in hdr) + " \\\\ \\midrule\\endhead")
        for r in body:
            r = (r + [""] * n)[:n]
            out.append(" & ".join(esc(c) for c in r) + " \\\\")
        out.append("\\bottomrule\\end{longtable}")
        rows = []
    for line in open(path):
        line = line.rstrip("\n")
        if line.startswith("|"):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
            continue
        flush()
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            h = line[3:].strip()
            if h in skip_headings:
                continue
            out.append("\\subsection*{" + esc(h) + "}")
        elif line.startswith("- "):
            out.append("\\noindent " + esc(line[2:]) + "\\par")
        elif line.strip():
            out.append(esc(line) + "\\par")
    flush()
    return "\n".join(out)

L = [r"""\documentclass[11pt]{article}
\usepackage[margin=2.0cm,landscape]{geometry}
\usepackage{booktabs,longtable,amsmath,amssymb,hyperref,etoolbox}
\AtBeginEnvironment{longtable}{\footnotesize}\setlength{\tabcolsep}{4pt}
\setlength{\tabcolsep}{3pt}
\renewcommand{\thetable}{S\arabic{table}}
\renewcommand{\thesection}{S\arabic{section}}
\title{Supplementary material for\\``Do explanations of network traffic classifiers point at what the model uses? A protocol-valid interventional audit''}
\date{}
\begin{document}
\maketitle
Every number in this document is generated from the per-run result files released with the code, by
\texttt{scripts/make\_supplementary\_v4.py} and the analysis scripts it reads (\texttt{stats\_v4.py}, \texttt{r4\_extras.py},
\texttt{r4\_analysis.py}, \texttt{sens\_v4.py}, \texttt{e5\_summary\_v4.py}). Real-traffic runs mask IP addresses unless stated otherwise.
Task names: iscx2 = ISCX VPN facebook vs.\ ftps; iscx\_vpn\_apps = ISCX VPN 9 applications; iscx\_nonvpn\_apps = ISCX
non-VPN 11 applications; ustc2 = USTC Miuref vs.\ Geodo; ustc\_malware = USTC 9 malware families; ustc\_all = USTC 18 classes;
vnat\_apps = VNAT non-VPN applications. Sources: ISCX VPN (iscx2, iscx\_vpn\_apps), ISCX non-VPN (iscx\_nonvpn\_apps),
USTC (ustc2, ustc\_malware, ustc\_all) and VNAT (vnat\_apps); tasks of one source share capture files.

\section{Data and splits}
Packets are parsed to IPv4/TCP; only the first 400,000 packets of each capture file are read. A flow is a bidirectional
5-tuple merged across the files of a class. Up to 5,000 (two-class tasks) or 2,000 (multi-class tasks; 1,000 for the
18-class task) packets per class are sampled across the class's files with at most one twentieth of the class from any
one flow. A class is kept if it has at least ten TCP flows and 200 TCP packets. About 70\% of each class's flows go to
training (at least five training and two test flows per class); among 64 random flow orders, the one whose packet share
is closest to 70\% is kept. The table lists, for seed 0, every class with its number of flows, training flows and the
training share of its packets.
"""]
# S1 from the real files directly
rows = []
for f in sorted(glob.glob(os.path.join(R, "real", "real_v4_*_ip_seed0.json"))):
    r = json.load(open(f))
    for k, v in r["split"].items():
        rows.append((r["task"], r["classes"][int(k)], v["flows"], v["train_flows"], v["train_share"]))
L.append("\\begin{longtable}{@{}llrrr@{}}\\toprule Task & Class & Flows & Training flows & Training share of packets \\\\ \\midrule\\endhead")
for t, c, fl, tf, sh in rows:
    L.append(f"{esc(t)} & {esc(c)} & {fl} & {tf} & {sh:.2f} \\\\")
L.append("\\bottomrule\\end{longtable}")
R4 = json.load(open(os.path.join(ST, "r4.json")))
if R4.get("train"):
    L.append(r"""\subsection*{Training of the byte CNN on real packets}
About 15\% of each class's training flows are held out for validation (at least one per class, leaving at least one for
training). Training stops after ten epochs without improvement of the validation loss, or at 200 epochs, and the weights
with the lowest validation loss are kept. Per task and mask: best epoch and epochs run (mean and range over seeds) and
test accuracy.""")
    L.append("\\begin{longtable}{@{}llllll@{}}\\toprule Task & Mask & Seeds & Best epoch, mean [min, max] & Epochs run, mean [min, max] & Test accuracy \\\\ \\midrule\\endhead")
    for k in sorted(R4["train"]):
        t, mk = k.split("|"); v = R4["train"][k]
        be = [x["best_epoch"] for x in v if x.get("best_epoch") is not None]; er = [x["epochs_run"] for x in v if x.get("epochs_run") is not None]
        ac = [x["acc"] for x in v]
        f3 = lambda a: f"{np.mean(a):.1f} [{min(a)}, {max(a)}]" if a else "--"
        L.append(f"{esc(t)} & {mk} & {len(v)} & {f3(be)} & {f3(er)} & {np.mean(ac):.3f} \\\\")
    L.append("\\bottomrule\\end{longtable}")
F20P = os.path.join(ST, "r4_fixed20.json")
R3DIR = os.environ.get("RESULTS3", "/home/user/results_v3")
if os.path.exists(F20P):
    F20 = json.load(open(F20P))["tasks"]
    acc20 = {}
    for f in glob.glob(os.path.join(R3DIR, "real", "real_v3_*_ip_seed*.json")):
        r3 = json.load(open(f)); c3 = r3["cnn"]
        acc20.setdefault(r3["task"], []).append(c3.get("test_acc", c3.get("gt", {}).get("acc")))
    accES = {k.split("|")[0]: np.mean([x["acc"] for x in v]) for k, v in R4.get("train", {}).items() if k.endswith("|ip")}
    L.append(r"""\subsection*{Fixed 20 epochs against early stopping (byte CNN, IP masked)}
The same splits, seeds and reference rule with the CNN trained for a fixed 20 epochs (left of each arrow) and with early
stopping (right). Cells give test accuracy, AUROC of saliency / data-baseline Integrated Gradients / zero-baseline
Integrated Gradients, false confidence of saliency / data-baseline Integrated Gradients, and the chance level. VNAT was
only run with early stopping.""")
    L.append("\\begin{longtable}{@{}lllll@{}}\\toprule Task & Accuracy & AUROC sal. / IG data / IG zero & FC sal. / IG data & chance \\\\ \\midrule\\endhead")
    g2 = lambda T, ex, m, t: T.get(f"ip|cnn|{ex}|{m}", {}).get(t, float("nan"))
    for t in sorted(R4["tasks"]["ip|cnn|Saliency|auroc@0.2"]):
        def cell(T):
            return (f"{g2(T, 'Saliency', 'auroc@0.2', t):.2f} / {g2(T, 'IG, data baseline', 'auroc@0.2', t):.2f} / {g2(T, 'IntegratedGradients', 'auroc@0.2', t):.2f}",
                    f"{g2(T, 'Saliency', 'fc@0.2', t):.2f} / {g2(T, 'IG, data baseline', 'fc@0.2', t):.2f}",
                    f"{g2(T, 'Saliency', 'chance@0.2', t):.2f}")
        es, fx = cell(R4["tasks"]), cell(F20) if t in F20.get("ip|cnn|Saliency|auroc@0.2", {}) else None
        a20 = f"{np.mean(acc20[t]):.2f}" if t in acc20 else "--"
        aes = f"{accES.get(t, float('nan')):.2f}"
        if fx is None:
            L.append(f"{esc(t)} & -- $\\to$ {aes} & -- $\\to$ {es[0]} & -- $\\to$ {es[1]} & -- $\\to$ {es[2]} \\\\")
        else:
            L.append(f"{esc(t)} & {a20} $\\to$ {aes} & {fx[0]} $\\to$ {es[0]} & {fx[1]} $\\to$ {es[1]} & {fx[2]} $\\to$ {es[2]} \\\\")
    L.append("\\bottomrule\\end{longtable}")

# S2 per task per explainer
st = json.load(open(os.path.join(ST, "stats_v4.json")))
L.append(r"""\section{Per-task results for every explainer}
False confidence (FC), recall, chance level and AUROC per task: mean over seeds with a seed-bootstrap 95\% interval
for FC. ``Perfect'' counts runs with FC $=0$ and recall $=1$. AUROC is undefined in runs without an unused candidate and
is averaged over the runs where it is defined. The pooled rows of this table are means of task means with a hierarchical
bootstrap interval; the main text and the tables below pool by source (mean of source means), which weights the four
capture sources equally.""")
for mask in ("ip", "none"):
    L.append(f"\\subsection*{{{'IP addresses masked' if mask == 'ip' else 'Without masking (five tasks, three seeds)'}}}")
    L.append("\\begin{longtable}{@{}llllllll@{}}\\toprule Model & Explainer & Task & FC [95\\% CI] & recall & chance & AUROC & n \\\\ \\midrule\\endhead")
    for key, ent in st["summary"].items():
        fam, mk, ex = key.split("|")
        if mk != mask:
            continue
        for t, m in sorted(ent["tasks"].items()):
            fc = m.get("fc", {}); rc = m.get("recall", {}); ch = m.get("chance", {}); au = m.get("auroc", {})
            ci = fc.get("ci", [np.nan, np.nan])
            g = lambda d: "--" if not d or d.get("mean") is None or (isinstance(d.get("mean"), float) and np.isnan(d["mean"])) else f"{d['mean']:.2f}"
            L.append(f"{fam.upper()} & {esc(ex)} & {esc(t)} & {fc.get('mean', np.nan):.2f} [{ci[0]:.2f}, {ci[1]:.2f}] & {g(rc)} & {g(ch)} & {g(au)} & {fc.get('n', 0)} \\\\")
        L.append(f"{fam.upper()} & {esc(ex)} & \\emph{{mean of tasks}} & {ent['fc']['mean_of_tasks']:.2f} [{ent['fc']['ci_hier'][0]:.2f}, {ent['fc']['ci_hier'][1]:.2f}] & "
                 f"{ent['recall']['mean_of_tasks']:.2f} & {ent['chance']['mean_of_tasks']:.2f} & "
                 f"{ent.get('auroc', {}).get('mean_of_tasks', float('nan')):.2f} & perfect {ent['perfect_runs']}/{ent['n_runs']} \\\\ \\midrule")
    L.append("\\bottomrule\\end{longtable}")

# S2 (cont.): oracle explainer, naming cuts and sources
EXS = {"cnn": ["Saliency", "SmoothGrad", "IntegratedGradients", "Grad x Input", "Occlusion (zero field)", "LIME", "DeepSHAP",
               "IG, data baseline", "KernelSHAP", "Oracle (reference excess)"]}
T4 = R4["tasks"]
SRCMAP = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN",
          "ustc2": "USTC", "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT"}
def mt(key):
    """Mean of source means (a source mean is the mean of its task means), ignoring undefined task values."""
    d = T4.get(key, {}); by = {}
    for t, x in d.items():
        if x is not None and not (isinstance(x, float) and np.isnan(x)):
            by.setdefault(SRCMAP.get(t, t), []).append(x)
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")
L.append(r"""\subsection*{Effect-proportional explainer and the naming cut (IP masked)}
The effect-proportional explainer's importance is the reference's own excess, $\max(\Exc(F),0)$, so it never names an
unused field and ranks used above unused candidates. Its recall is not an upper bound: a field is used at 5\% of the largest
excess but named only at the naming cut, and an explainer whose importance is spread more evenly names more fields. Cells give FC / recall, mean of source means, at naming cuts of 5, 10 and 20\% of the largest importance;
the last column is AUROC, which does not depend on the cut.""".replace("\\Exc", "\\mathrm{Exc}"))
L.append("\\begin{longtable}{@{}lllllll@{}}\\toprule Model & Explainer & chance & cut 5\\% & cut 10\\% & cut 20\\% & AUROC \\\\ \\midrule\\endhead")
for fam in ("cnn", "rf", "xgb"):
    exs = sorted({k.split("|")[2] for k in T4 if k.startswith(f"ip|{fam}|")}, key=lambda e: (e.startswith("Oracle"), e))
    for ex in exs:
        cells = [f"{mt(f'ip|{fam}|{ex}|fc@{c}'):.2f} / {mt(f'ip|{fam}|{ex}|recall@{c}'):.2f}" for c in ("0.05", "0.1", "0.2")]
        L.append(f"{fam.upper()} & {esc(ex)} & {mt(f'ip|{fam}|{ex}|chance@0.2'):.2f} & " + " & ".join(cells) + f" & {mt(f'ip|{fam}|{ex}|auroc@0.2'):.2f} \\\\")
    L.append("\\midrule")
L.append("\\bottomrule\\end{longtable}")
SRC = R4["sources"]
srcs = [s for s in ("ISCX VPN", "ISCX non-VPN", "USTC", "VNAT") if s in SRC.get("ip|cnn|Saliency|fc@0.2", {})]
L.append(r"""\subsection*{Results by capture source (byte CNN, IP masked)}
Mean over the tasks of each source (ISCX VPN: two tasks; ISCX non-VPN: one; USTC: three; VNAT: one). Cells give
FC / chance / AUROC at the 20\% naming cut; the last column is the mean of source means.""")
L.append("\\begin{longtable}{@{}l" + "l" * (len(srcs) + 1) + "@{}}\\toprule Explainer & " + " & ".join(srcs) + " & mean of sources \\\\ \\midrule\\endhead")
for ex in EXS["cnn"]:
    k = lambda m: SRC.get(f"ip|cnn|{ex}|{m}", {})
    fc, ch, au = k("fc@0.2"), k("chance@0.2"), k("auroc@0.2")
    if not fc:
        continue
    cells = [f"{fc[s]:.2f} / {ch[s]:.2f} / {au[s]:.2f}" for s in srcs]
    ms = lambda d: float(np.nanmean([d[s] for s in srcs]))
    L.append(f"{esc(ex)} & " + " & ".join(cells) + f" & {ms(fc):.2f} / {ms(ch):.2f} / {ms(au):.2f} \\\\")
L.append("\\bottomrule\\end{longtable}")

L.append(r"""\subsection*{How coarse is AUROC per run? (byte CNN, IP masked)}
Per-run AUROC compares the used with the unused candidates, and most runs have few unused candidates, so it takes few
distinct values. \texttt{tcp.flags} is unused in every masked CNN run. Per task: mean number of unused candidates per run, share
of runs in which \texttt{tcp.flags} is unused, and for each explainer AUROC / AUROC with \texttt{tcp.flags} removed from
the candidates / Spearman correlation of importance with the excess over all candidates (no threshold). AUROC without
\texttt{tcp.flags} is averaged over the runs in which it is defined. The last column is the mean of source means.""")
tasks4 = sorted(T4.get("ip|cnn|Saliency|n_unused", {}))
L.append("\\begin{longtable}{@{}l" + "l" * len(tasks4) + "l@{}}\\toprule & " + " & ".join(esc(t) for t in tasks4) + " & mean of sources \\\\ \\midrule\\endhead")
nu = T4.get("ip|cnn|Saliency|n_unused", {}); fu = T4.get("ip|cnn|Saliency|flags_unused", {})
L.append("unused candidates per run & " + " & ".join(f"{nu[t]:.1f}" for t in tasks4) + f" & {mt('ip|cnn|Saliency|n_unused'):.1f} \\\\")
L.append("tcp.flags unused (share of runs) & " + " & ".join(f"{fu[t]:.2f}" for t in tasks4) + f" & {mt('ip|cnn|Saliency|flags_unused'):.2f} \\\\ \\midrule")
for ex in EXS["cnn"][:-1]:
    a_, b_, r_ = (T4.get(f"ip|cnn|{ex}|{m}", {}) for m in ("auroc@0.2", "auroc_noflags", "rho"))
    if not a_:
        continue
    f = lambda d, t: "--" if t not in d or d[t] is None or (isinstance(d[t], float) and np.isnan(d[t])) else f"{d[t]:.2f}"
    L.append(f"{esc(ex)} & " + " & ".join(f"{f(a_, t)} / {f(b_, t)} / {f(r_, t)}" for t in tasks4)
             + f" & {mt(f'ip|cnn|{ex}|auroc@0.2'):.2f} / {mt(f'ip|cnn|{ex}|auroc_noflags'):.2f} / {mt(f'ip|cnn|{ex}|rho'):.2f} \\\\")
L.append("\\bottomrule\\end{longtable}")

# S3 contrasts: the markdown section of stats_v4.md
L.append(r"""\section{Planned contrasts}
All planned contrasts, for both masks and three metrics. Columns: mean of task means [hierarchical bootstrap 95\% CI],
tasks with a positive/negative difference, exact sign-flip $p$ over task means (with its minimum attainable value),
Holm-adjusted sign-flip $p$ over all contrasts of one metric, and the $p$-value of a random-intercept mixed model over runs
with task as the group.""")
md = open(os.path.join(ST, "stats_v4.md")).read()
sec = md[md.index("## Planned contrasts"):]
tmp = os.path.join(ST, "_contrasts.md"); open(tmp, "w").write(sec)
L.append(md_tables(tmp, skip_headings=("Planned contrasts (A - B), Holm over all contrasts of one metric",)))

# S4 reference labels
L.append(r"""\section{Reference labels}
Used candidates per task (share of seeds in which each field is labelled necessary or redundant), the labels that the
matched checksum control changes relative to a single null floor, the runs in which an explainer gives at least 20\% of
its maximum importance to a masked address, and the effect per actual change for fields that \textsc{PacketDO} changes
in fewer than half of the packets.""")
used = defaultdict(lambda: defaultdict(Counter)); nrun = defaultdict(Counter)
for f in sorted(glob.glob(os.path.join(R, "real", "real_v4_*_ip_seed*.json"))):
    r = json.load(open(f))
    for fam in ("cnn", "rf", "xgb"):
        g = r[fam]["gt"]; nrun[fam][r["task"]] += 1
        for c in g["candidates"]:
            if g["labels"][c] != "unused":
                used[fam][r["task"]][c] += 1
L.append("\\subsection*{Used candidates (share of five seeds)}")
L.append("\\begin{longtable}{@{}lll@{}}\\toprule Model & Task & Used fields (share of seeds) \\\\ \\midrule\\endhead")
for fam in ("cnn", "rf", "xgb"):
    for t in sorted(used[fam]):
        n = nrun[fam][t]
        txt = ", ".join(f"{esc(k)} ({v / n:.1f})" for k, v in sorted(used[fam][t].items(), key=lambda kv: -kv[1]))
        L.append(f"{fam.upper()} & {esc(t)} & \\parbox[t]{{17cm}}{{{txt}}} \\\\")
L.append("\\bottomrule\\end{longtable}")
L.append(md_tables(os.path.join(ST, "extras.md"), skip_headings=("Split, seed 0 (flows per class, training share of packets)",)).split("\\subsection*{Round-3 split")[0])

# S5 unmasked (table built from S2's none rows already); add short text
L.append(r"""\section{Unmasked inputs}
Per-task results without IP masking are in the second table of Section S2. Under the matched reference
\texttt{ip.src} or \texttt{ip.dst} is used in every unmasked run by every model.""")

# S6 ET-BERT
L.append(r"""\section{Pretrained Transformers: ET-BERT and YaTC}
\subsection*{ET-BERT main runs: used candidates}""")
L.append("\\begin{longtable}{@{}lllp{12cm}@{}}\\toprule Task & Input & seed, accuracy & Used candidates \\\\ \\midrule\\endhead")
for f in sorted(glob.glob(os.path.join(R, "etbert", "etbert_v3_*.json"))):
    r = json.load(open(f)); g = r["etbert"]["gt"]
    b = os.path.basename(f)[len("etbert_v3_"):-5]
    task, rest = b.split("_header_masked_") if "_header_masked_" in b else b.split("_native_")
    var = "header, IPs masked" if "header_masked" in b else "native"
    us = [c for c in g["candidates"] if g["labels"][c] != "unused"]
    L.append(f"{esc(task)} & {var} & {rest.replace('seed', '')}, {r.get('test_acc', 0):.3f} & {esc(', '.join(us))} \\\\")
L.append("\\bottomrule\\end{longtable}")
L.append(r"""\subsection*{Additional native runs (preliminary sample, single null floor)}
Native ET-BERT runs on a preliminary sample of the captures drawn without the per-flow cap (three and ten fine-tuning
epochs), scored on candidates only: fields that are visible to the model (the native encoding strips the IP header and
ports) and that the intervention changes. Their labels use a single null floor rather than the matched control, so
these rows are a consistency check. The last column scores all fields, including the stripped ones.""")
nr = json.load(open(os.path.join(R, "etbert_native_rescored.json")))
L.append("\\begin{longtable}{@{}llp{2.9cm}lllll@{}}\\toprule Run & acc. & used & chance & Attention FC/rec./AUROC & Saliency FC/rec./AUROC & IG FC/rec./AUROC & FC, all fields (Att./Sal./IG) \\\\ \\midrule\\endhead")
for k, v in nr.items():
    a = v["audit"]; o = v.get("audit_old", {})
    cell = lambda e: f"{a[e]['fc']:.2f}/{a[e]['recall']:.2f}/" + ("--" if a[e].get('auroc') is None or (isinstance(a[e].get('auroc'), float) and np.isnan(a[e]['auroc'])) else f"{a[e]['auroc']:.2f}")
    ch = a["Attention"].get("chance", float("nan"))
    L.append(f"{esc(k)} & {v['test_acc']:.2f} & {esc(', '.join(v['used']))} & {ch:.2f} & {cell('Attention')} & {cell('Saliency')} & {cell('IntegratedGradients')} & "
             f"{o.get('Attention', {}).get('fc', float('nan')):.2f}/{o.get('Saliency', {}).get('fc', float('nan')):.2f}/{o.get('IntegratedGradients', {}).get('fc', float('nan')):.2f} \\\\")
L.append("\\bottomrule\\end{longtable}")

# S6 (cont.) YaTC
YX = ("Attention", "Saliency", "Grad x Input", "IntegratedGradients", "IG, data baseline")
yfiles = sorted(glob.glob(os.path.join(R, "yatc", "yatc_v3_*.json")))
if yfiles:
    L.append(r"""\subsection*{YaTC: per-run reference and audit}
YaTC fine-tuned from the released pre-trained encoder (200 epochs, addresses zeroed), three seeds per task. The
reference uses flow-level \textsc{PacketDO} with a matched checksum control on up to 200 test flows (all 88 test flows
on ISCX 2-class). Top field: the candidate with the largest excess, with its excess and the share of flows whose
prediction it flips. Cells give FC / recall / AUROC on the candidate fields.""")
    L.append("\\begin{longtable}{@{}lllp{4.2cm}llllll@{}}\\toprule Task & seed, acc. & top field (excess, flips) & used & chance & "
             + " & ".join(["Attention", "Saliency", "Grad$\\times$Input", "IG zero", "IG data"]) + " \\\\ \\midrule\\endhead")
    pad = {}
    for f in yfiles:
        r = json.load(open(f)); y = r["yatc"]; g = y["gt"]; s_ = g["summary"]
        us = [c for c in g["candidates"] if g["labels"][c] != "unused"]
        best = max(g["candidates"], key=lambda c: s_[c]["excess"])
        cells = []
        for e in YX:
            a = y["audit"][e]; au = a.get("auroc")
            cells.append(f"{a['fc']:.2f}/{a['recall']:.2f}/" + ("--" if au is None or (isinstance(au, float) and np.isnan(au)) else f"{au:.2f}"))
        ch = y["audit"]["Saliency"]["chance"]
        L.append(f"{esc(r['task'])} & {r['seed']}, {y['test_acc']:.3f} & {esc(best)} ({s_[best]['excess']:.3f}, {s_[best]['flip']:.2f}) & "
                 f"{esc(', '.join(us))} & {ch:.2f} & " + " & ".join(cells) + " \\\\")
        for e, bm in y["byte_mass"].items():
            pad.setdefault((r["task"], e), []).append((bm.get("pad", 0.0), sum(bm.values())))
    L.append("\\bottomrule\\end{longtable}")
    L.append(r"""\subsection*{YaTC: attribution mass outside the protocol fields}
Share of each explainer's absolute attribution that falls on zero padding (header bytes beyond the header length,
missing payload bytes, missing packets) and on all positions outside the intervenable fields (padding, lengths,
checksums, options, addresses), mean of three seeds. The candidate-field audit sees only the remainder.""")
    L.append("\\begin{longtable}{@{}lccc@{}}\\toprule Task & Saliency pad / outside & Attention pad / outside & IG zero pad / outside \\\\ \\midrule\\endhead")
    for t in sorted({k[0] for k in pad}):
        row = []
        for e in ("Saliency", "Attention", "IntegratedGradients"):
            v = pad.get((t, e), [])
            row.append(f"{np.mean([a for a, b in v]):.2f} / {np.mean([b for a, b in v]):.2f}" if v else "--")
        L.append(f"{esc(t)} & " + " & ".join(row) + " \\\\")
    L.append("\\bottomrule\\end{longtable}")

# S7 sensitivity
L.append(r"""\section{Sensitivity to the necessity rule and the naming threshold}
Labels recomputed from the stored per-field excesses and standard errors with $k\in\{2,3,4\}$ standard errors and a
relative cut of 2, 5, 10 or 20\% of the largest excess; stored field attributions rescored with naming thresholds of
10, 20, 30 and 50\% of the maximum (the latter only under the main rule, $k=3$, 5\%). Cells give FC / recall / AUROC,
mean of source means. Setting names: k = standard errors, rel = relative cut, thr = naming threshold.""")
L.append(md_tables(os.path.join(ST, "sens_v4.md")))
if os.path.exists(os.path.join(ST, "sens_yatc_v3.md")):
    L.append(r"""\subsection*{YaTC}
YaTC labels recomputed with $k=3$ standard errors and a relative cut of 0 (standard-error rule alone), 1, 2, 5 or 10\%
of the largest excess; naming threshold 20\%. Cells give FC / recall / AUROC, mean of four task means; the second
table gives where each explainer ranks the field with the largest excess.""")
    L.append(md_tables(os.path.join(ST, "sens_yatc_v3.md")))

# S8 deletion
L.append(r"""\section{Deletion curves}
Deletion AOPC under \textsc{PacketDO} with common random draws, as a share of the range from a random ordering (0) to the
excess ordering (1, fields sorted by their excess on the other half), beside FC and recall on the
disjoint half of the packets; within-run rank correlation between deletion share and FC; and Kendall $\tau$ between the
explainer rankings produced by \textsc{PacketDO} deletion and by deletion with each other operator.""")
L.append(md_tables(os.path.join(ST, "e5_summary.md")))

L.append(r"""\section{Reproducibility}
All runs were executed as Kaggle notebooks (CPU for the CNN and tree models, GPU for ET-BERT and YaTC) with
pinned versions (PyTorch 2.6.0, scikit-learn 1.5.2, SHAP 0.52.0, Scapy 2.7.0, transformers 4.46.3). Runners:
\texttt{realdata\_v2/run\_real\_v2.py} (real packets, with \texttt{--refop} for the operator comparison),
\texttt{benchmark/run\_audit\_v3.py} (synthetic convergence and sweep), \texttt{etbert\_v2/run\_etbert\_v2.py},
\texttt{yatc\_v2/run\_yatc\_v2.py} and \texttt{e1\_operator\_validity/run\_e5\_v3.py} (deletion curves). Each writes one
JSON file per run with the reference summary, labels, candidates and audit, and one NPZ file with the field attributions,
from which every table in the paper and in this document is recomputed.
\end{document}
""")
open(OUT, "w").write("\n".join(L))
print("wrote", OUT)
