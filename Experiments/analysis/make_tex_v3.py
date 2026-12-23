"""Write the round-3 LaTeX tables for the manuscript from the result summaries.
Usage: python make_tex_v3.py RESULTS_DIR OUT_DIR"""
import glob, json, os, sys
import numpy as np

R, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
num = json.load(open(os.path.join(R, "tables", "numbers.json")))
st = json.load(open(os.path.join(R, "stats", "stats_v3.json")))
e5 = json.load(open(os.path.join(R, "stats", "e5_summary.json")))
f2 = lambda x: "--" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.2f}"
TASKS = ["iscx2", "iscx_vpn_apps", "iscx_nonvpn_apps", "ustc2", "ustc_malware", "ustc_all"]
TNAME = ["ISCX 2", "ISCX VPN 9 apps", "ISCX non-VPN 11 apps", "USTC 2", "USTC 9 fam.", "USTC 18 cl."]
SH = {"Saliency": "Saliency", "SmoothGrad": "SmoothGrad", "IntegratedGradients": "IG, zero baseline",
      "Grad x Input": "Grad\\,$\\times$\\,Input", "Occlusion (zero field)": "Occlusion, zero field", "LIME": "LIME",
      "DeepSHAP": "DeepSHAP", "IG, data baseline": "IG, data baseline", "KernelSHAP": "KernelSHAP",
      "Impurity (global)": "Impurity (global)", "Gain (global)": "Gain (global)",
      "TreeSHAP path-dependent": "TreeSHAP, path-dep.", "TreeSHAP interventional": "TreeSHAP, interv."}
CNN = ["Saliency", "SmoothGrad", "IntegratedGradients", "Grad x Input", "Occlusion (zero field)", "LIME",
       "DeepSHAP", "IG, data baseline", "KernelSHAP"]
TREE = ["Impurity (global)", "TreeSHAP path-dependent", "TreeSHAP interventional", "KernelSHAP", "LIME"]
XGB = ["Gain (global)", "TreeSHAP path-dependent", "TreeSHAP interventional", "KernelSHAP", "LIME"]

# ---------------- main real-traffic table
L = [r"\begin{tabular}{@{}llccccccccc@{}}", r"\toprule",
     r" & & " + " & ".join(TNAME) + r" & \multicolumn{3}{c}{mean of tasks} \\",
     r"Model & Explainer & \multicolumn{6}{c}{$\FC$ / recall} & $\FC$ & recall & AUROC \\", r"\midrule"]
for fam, exs, nm in (("cnn", CNN, "CNN"), ("rf", TREE, "RF"), ("xgb", XGB, "XGB")):
    for i, ex in enumerate(exs):
        s = st["summary"][f"{fam}|ip|{ex}"]
        cells = [f"{f2(s['tasks'][t]['fc']['mean'])} / {f2(s['tasks'][t]['recall']['mean'])}" for t in TASKS]
        L.append(f"{nm if i == 0 else ''} & {SH[ex]} & " + " & ".join(cells) +
                 f" & {f2(s['fc']['mean_of_tasks'])} & {f2(s['recall']['mean_of_tasks'])} & {f2(s['auroc']['mean_of_tasks'])} \\\\")
    s = st["summary"][f"{fam}|ip|{exs[0]}"]
    L.append(f" & \\emph{{chance level of $\\FC$}} & " + " & ".join(f2(s['tasks'][t]['chance']['mean']) for t in TASKS) +
             f" & {f2(s['chance']['mean_of_tasks'])} & & \\\\")
    L.append(r"\midrule" if fam != "xgb" else r"\bottomrule")
L.append(r"\end{tabular}")
open(os.path.join(OUT, "tab_real.tex"), "w").write("\n".join(L) + "\n")

# ---------------- contrasts
CON = [("cnn", "Saliency - IG, data baseline", "Saliency $-$ IG, data baseline"),
       ("cnn", "Saliency - DeepSHAP", "Saliency $-$ DeepSHAP"),
       ("cnn", "Saliency - KernelSHAP", "Saliency $-$ KernelSHAP"),
       ("cnn", "Saliency - IntegratedGradients", "Saliency $-$ IG, zero baseline"),
       ("cnn", "IntegratedGradients - IG, data baseline", "IG, zero $-$ IG, data baseline"),
       ("cnn", "SmoothGrad - Saliency", "SmoothGrad $-$ Saliency"),
       ("cnn", "LIME - KernelSHAP", "LIME $-$ KernelSHAP"),
       ("xgb", "KernelSHAP - TreeSHAP interventional", "XGB: KernelSHAP $-$ TreeSHAP, interv."),
       ("xgb", "LIME - TreeSHAP interventional", "XGB: LIME $-$ TreeSHAP, interv.")]
def pf(p):
    return "--" if p is None or (isinstance(p, float) and np.isnan(p)) else (f"{p:.3f}" if p >= 0.001 else f"{p:.0e}".replace("e-0", "e-"))
L = [r"\begin{tabular}{@{}lcccccc@{}}", r"\toprule",
     r"Contrast & \multicolumn{2}{c}{$\Delta\FC$} & \multicolumn{2}{c}{$\Delta$AUROC} & \multicolumn{2}{c}{$\Delta$recall} \\",
     r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
     r" & mean [95\% CI] & $+$/$-$, $p$ & mean [95\% CI] & $+$/$-$, $p$ & mean [95\% CI] & $+$/$-$, $p$ \\", r"\midrule"]
for fam, key, name in CON:
    cells = []
    for m in ("fc", "auroc", "recall"):
        c = st["contrasts"].get(f"{fam}|ip|{key}|{m}")
        if c is None:
            cells += ["--", "--"]; continue
        lo, hi = c["ci_hier"]
        cells.append(f"{c['mean_of_tasks']:+.2f} [{lo:+.2f}, {hi:+.2f}]")
        cells.append(f"{c['tasks_positive']}/{c['tasks_negative']}, {c['signflip_p']:.3f}")
    L.append(name + " & " + " & ".join(cells) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
open(os.path.join(OUT, "tab_contrasts.tex"), "w").write("\n".join(L) + "\n")

# ---------------- reference operators
OPS = [("packetdo", r"\pdo{}"), ("cond_group", "same-flow"), ("cond_knn", "kNN-cond."), ("mean_fix", "mean, fixed"),
       ("zero_fix", "zero, fixed"), ("zero_mask", "zero mask")]
nec = json.load(open(os.path.join(R, "stats", "refop_necessary.json")))
L = [r"\begin{tabular}{@{}ll" + "c" * len(OPS) + r"@{}}", r"\toprule",
     "Model & Explainer & " + " & ".join(n for _, n in OPS) + r" \\", r"\midrule"]
for fam, exs, nm in (("cnn", CNN, "CNN"), ("rf", TREE, "RF")):
    for i, ex in enumerate(exs):
        cells = []
        for op, _ in OPS:
            v = num.get(f"refop|{fam}|{ex}|{op}")
            cells.append("--" if v is None else f"{v['fc']:.2f} / {v['recall']:.2f}")
        L.append(f"{nm if i == 0 else ''} & {SH[ex]} & " + " & ".join(cells) + r" \\")
    L.append(f" & \\emph{{necessary candidates}} & " + " & ".join(f"{nec[f'{op}|{fam}']:.1f}" for op, _ in OPS) + r" \\")
    L.append(r"\midrule" if fam == "cnn" else r"\bottomrule")
L.append(r"\end{tabular}")
open(os.path.join(OUT, "tab_refop.tex"), "w").write("\n".join(L) + "\n")

# ---------------- synthetic
SYN = [("binary", 0.5), ("binary", 0.7), ("binary", 0.9), ("binary", 1.0), ("winonly", 0.7), ("winonly", 1.0), ("xor", 0.9), ("4class", 0.9)]
SNAME = {"binary": "Binary", "winonly": "Window only", "xor": "XOR", "4class": "Four-class"}
rows = json.load(open(os.path.join(R, "tables", "synth_rows.json")))
SX = ["Saliency", "SmoothGrad", "IntegratedGradients", "Grad x Input", "DeepSHAP", "IG, data baseline", "KernelSHAP", "LIME"]
SXN = ["Saliency", "SmoothGrad", "IG (zero)", "G$\\times$I", "DeepSHAP", "IG (data)", "KernelSHAP", "LIME"]
L = [r"\begin{tabular}{@{}lcccc" + "c" * len(SX) + r"@{}}", r"\toprule",
     r"Task & $p$ & acc. & steps & chance & " + " & ".join(SXN) + r" \\", r"\midrule"]
for data, p in SYN:
    rr = [x for x in rows if x["data"] == data and abs(x["p"] - p) < 1e-9 and x["model"] == "cnn"][0]
    ch = num.get(f"synth|{data}|{p}|cnn|Saliency", {}).get("chance")
    cells = []
    for ex in SX:
        if ex in rr["fc"]:
            cells.append(f"{rr['fc'][ex]:.2f}/{rr['recall'][ex]:.2f}")
        else:
            cells.append("--")
    L.append(f"{SNAME[data]} & {p:.1f} & {rr['acc']:.2f} & {rr['best_step']:.0f} & {f2(ch)} & " + " & ".join(cells) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
open(os.path.join(OUT, "tab_synth.tex"), "w").write("\n".join(L) + "\n")

# ---------------- ET-BERT
EB = [("ISCX 2", "header_masked", 1.00), ("ISCX 9 apps", "header_masked", 1.00), ("ISCX 9 apps", "native", 0.98),
      ("USTC 2", "header_masked", 0.99), ("USTC 9 fam.", "header_masked", 0.91)]
VN = {"header_masked": "header, IPs masked", "native": "native"}
L = [r"\begin{tabular}{@{}llcccccc@{}}", r"\toprule",
     r"Task & Input & acc. & chance & Attention & Saliency & Integrated Gradients \\",
     r" & & & & \multicolumn{3}{c}{$\FC$ / recall / AUROC} \\", r"\midrule"]
for t, v, acc in EB:
    ch = num[f"etbert|{t}|{v}|Attention"]["chance"]
    cells = []
    for ex in ("Attention", "Saliency", "IntegratedGradients"):
        x = num[f"etbert|{t}|{v}|{ex}"]
        cells.append(f"{x['fc']:.2f} / {x['recall']:.2f} / {x['auroc']:.2f}")
    L.append(f"{t} & {VN[v]} & {acc:.2f} & {ch:.2f} & " + " & ".join(cells) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
open(os.path.join(OUT, "tab_etbert.tex"), "w").write("\n".join(L) + "\n")

# ---------------- deletion
L = [r"\begin{tabular}{@{}lcccccc@{}}", r"\toprule",
     r" & \multicolumn{3}{c}{Synthetic CNN ($p=0.5$--$1.0$)} & \multicolumn{3}{c}{Real CNN (six tasks)} \\",
     r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
     r"Explainer & AOPC / oracle & $\FC$ & recall & AOPC / oracle & $\FC$ & recall \\", r"\midrule"]
for ex in CNN:
    if ex == "Occlusion (zero field)":
        continue
    a = e5.get(f"synthetic|cnn|{ex}"); b = e5.get(f"real|cnn|{ex}")
    L.append(f"{SH[ex]} & {a['share']:.2f} & {a['fc']:.2f} & {a['recall']:.2f} & {b['share']:.2f} & {b['fc']:.2f} & {b['recall']:.2f} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]
open(os.path.join(OUT, "tab_deletion.tex"), "w").write("\n".join(L) + "\n")
print("wrote", sorted(os.listdir(OUT)))

# ---------------- YaTC (only once its results exist)
yf = sorted(glob.glob(os.path.join(R, "yatc", "yatc_v3_*.json")))
if yf:
    from collections import defaultdict
    YT = {"iscx2": "ISCX 2", "iscx_vpn_apps": "ISCX VPN 9 apps", "ustc2": "USTC 2", "ustc_malware": "USTC 9 fam."}
    agg = defaultdict(lambda: defaultdict(list)); usedc = defaultdict(lambda: defaultdict(int)); nseed = defaultdict(int)
    for f in yf:
        r = json.load(open(f)); t = r["task"]; y = r["yatc"]; g = y["gt"]; nseed[t] += 1
        agg[t]["acc"].append(y["test_acc"])
        cand = g["candidates"]; agg[t]["ncand"].append(len(cand))
        for c in cand:
            if g["labels"][c] != "unused":
                usedc[t][c] += 1
        for ex in ("Attention", "Saliency", "IntegratedGradients", "Grad x Input", "IG, data baseline"):
            a = y["audit"][ex]
            for m in ("fc", "recall", "auroc", "chance"):
                v = a.get(m)
                if v is not None and not (isinstance(v, float) and np.isnan(v)):
                    agg[t][f"{ex}|{m}"].append(v)
    mean = lambda v: float(np.mean(v)) if v else float("nan")
    YX = ("Attention", "Saliency", "Grad x Input", "IntegratedGradients", "IG, data baseline")
    L = [r"\begin{tabular}{@{}lcclccccc@{}}", r"\toprule",
         r"Task & acc. & chance & & Attention & Saliency & Grad\,$\times$\,Input & IG, zero & IG, data \\", r"\midrule"]
    first = True
    for t in ("iscx2", "iscx_vpn_apps", "ustc2", "ustc_malware"):
        if t not in agg:
            continue
        A = agg[t]
        if not first:
            L.append(r"\addlinespace")
        first = False
        for i, (m, lab) in enumerate((("fc", r"$\FC$"), ("recall", "recall"), ("auroc", "AUROC"))):
            head = f"{YT[t]} & {mean(A['acc']):.2f} & {f2(mean(A['Saliency|chance']))}" if i == 0 else " & & "
            L.append(f"{head} & {lab} & " + " & ".join(f2(mean(A[ex + '|' + m])) for ex in YX) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(OUT, "tab_yatc.tex"), "w").write("\n".join(L) + "\n")
    json.dump({t: {"used": dict(usedc[t]), "seeds": nseed[t], **{k: mean(v) for k, v in agg[t].items()}} for t in agg},
              open(os.path.join(R, "stats", "yatc_summary.json"), "w"), indent=1)
    print("yatc tasks", sorted(agg))
