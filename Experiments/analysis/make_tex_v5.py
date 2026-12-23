"""Write the round-4 LaTeX tables for the manuscript from the result summaries.
Usage: python make_tex_v4.py RESULTS_DIR OUT_DIR"""
import glob, json, os, sys
import numpy as np

R, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
num = json.load(open(os.path.join(R, "tables", "numbers.json")))
st = json.load(open(os.path.join(R, "stats", "stats_v4.json")))
e5 = json.load(open(os.path.join(R, "stats", "e5_summary.json")))
sg = lambda x: (f"{x:+.2f}").replace("-", "$-$")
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

r4 = json.load(open(os.path.join(R, "stats", "r4.json")))
orc = json.load(open(os.path.join(R, "stats", "oracle_other.json")))
SOURCE = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN",
          "ustc2": "USTC", "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT"}
SRCS = ["ISCX VPN", "ISCX non-VPN", "USTC", "VNAT"]
TASKS = [t for t in TASKS + ["vnat_apps"] if t in r4["tasks"].get("ip|cnn|Saliency|fc@0.2", {})]
TNAME = {"iscx2": "ISCX 2", "iscx_vpn_apps": "ISCX VPN 9", "iscx_nonvpn_apps": "ISCX non-VPN 11",
         "ustc2": "USTC 2", "ustc_malware": "USTC 9", "ustc_all": "USTC 18", "vnat_apps": "VNAT"}
ORC = "Oracle (reference excess)"
def T(mask, fam, ex, m):
    return r4["tasks"].get(f"{mask}|{fam}|{ex}|{m}", {})
def mt(d, tasks):
    v = [d[t] for t in tasks if t in d and d[t] == d[t]]
    return float(np.mean(v)) if v else float("nan")
def ms(d, tasks):
    """Mean of source means: tasks of one source share captures, so each source gets equal weight."""
    by = {}
    for t in tasks:
        if t in d and d[t] == d[t]:
            by.setdefault(SOURCE[t], []).append(d[t])
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")

# ---------------- main real-traffic table (round 4): FC / AUROC per task, chance row, oracle row
L = [r"\begin{tabular}{@{}ll" + "c" * len(TASKS) + r"ccccc@{}}", r"\toprule",
     r" & & " + " & ".join(TNAME[t] for t in TASKS) + r" & \multicolumn{5}{c}{mean of sources} \\",
     r"\cmidrule(lr){3-" + str(2 + len(TASKS)) + r"}\cmidrule(lr){" + str(3 + len(TASKS)) + "-" + str(7 + len(TASKS)) + "}",
     r"Model & Explainer & \multicolumn{" + str(len(TASKS)) + r"}{c}{$\FC$ / AUROC} & $\FC$ & below chance & recall & AUROC & $\rho$ \\", r"\midrule"]
for fam, exs, nm in (("cnn", CNN, "CNN"), ("rf", TREE, "RF"), ("xgb", XGB, "XGB")):
    for i, ex in enumerate(exs + [ORC]):
        fc, au, ch = T("ip", fam, ex, "fc@0.2"), T("ip", fam, ex, "auroc@0.2"), T("ip", fam, ex, "chance@0.2")
        rc, rho = T("ip", fam, ex, "recall@0.2"), T("ip", fam, ex, "rho")
        cells = [f"{f2(fc.get(t))} / {f2(au.get(t))}" for t in TASKS]
        below = sum(1 for t in TASKS if fc.get(t, 1) < ch.get(t, 0) - 1e-9)
        name = r"\emph{effect-prop.}" if ex == ORC else SH[ex]
        L.append(f"{nm if i == 0 else ''} & {name} & " + " & ".join(cells) +
                 f" & {f2(ms(fc, TASKS))} & {below}/{len(TASKS)} & {f2(ms(rc, TASKS))} & {f2(ms(au, TASKS))} & {f2(ms(rho, TASKS))} \\\\")
    ch = T("ip", fam, exs[0], "chance@0.2")
    L.append(r" & \emph{chance level of $\FC$} & " + " & ".join(f2(ch.get(t)) for t in TASKS) + f" & {f2(ms(ch, TASKS))} & & & & \\\\")
    L.append(r"\midrule" if fam != "xgb" else r"\bottomrule")
L.append(r"\end{tabular}")
open(os.path.join(OUT, "tab_real.tex"), "w").write("\n".join(L) + "\n")

# ---------------- contrasts by task and by data source (descriptive)
from itertools import product
def signflip_p(d):
    d = np.asarray([x for x in d if x == x]); n = len(d)
    if n == 0:
        return float("nan")
    obs = abs(d.mean()); cnt = 0
    for sg in product((1, -1), repeat=n):
        cnt += abs((np.array(sg) * d).mean()) >= obs - 1e-12
    return cnt / 2 ** n
CON4 = [("cnn", "Saliency", "IG, data baseline", "Saliency $-$ IG, data baseline"),
        ("cnn", "Saliency", "DeepSHAP", "Saliency $-$ DeepSHAP"),
        ("cnn", "Saliency", "KernelSHAP", "Saliency $-$ KernelSHAP"),
        ("cnn", "SmoothGrad", "IG, data baseline", "SmoothGrad $-$ IG, data baseline"),
        ("cnn", "Saliency", "IntegratedGradients", "Saliency $-$ IG, zero baseline"),
        ("cnn", "IntegratedGradients", "IG, data baseline", "IG, zero $-$ IG, data baseline"),
        ("cnn", "LIME", "KernelSHAP", "LIME $-$ KernelSHAP")]
CONTRAST_OUT = {}
L = [r"\begin{tabular}{@{}lcccccc@{}}", r"\toprule",
     r"Contrast & \multicolumn{3}{c}{$\Delta$AUROC} & \multicolumn{3}{c}{$\Delta\FC$} \\",
     r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
     r" & mean & tasks $+$/$-$ & sources $+$/$-$ & mean & tasks $+$/$-$ & sources $+$/$-$ \\", r"\midrule"]
for fam, A, B, name in CON4:
    cells = []
    for m in ("auroc@0.2", "fc@0.2"):
        a, b = T("ip", fam, A, m), T("ip", fam, B, m)
        dt = {t: a[t] - b[t] for t in TASKS if t in a and t in b and a[t] == a[t] and b[t] == b[t]}
        ds = {}
        for t, v in dt.items():
            ds.setdefault(SOURCE[t], []).append(v)
        ds = {k: float(np.mean(v)) for k, v in ds.items()}
        pos, neg = sum(v > 1e-9 for v in dt.values()), sum(v < -1e-9 for v in dt.values())
        sp, sn = sum(v > 1e-9 for v in ds.values()), sum(v < -1e-9 for v in ds.values())
        mean_src = float(np.mean(list(ds.values()))) if ds else float("nan")
        CONTRAST_OUT[f"{A}|{B}|{m}"] = {"tasks": dt, "sources": ds, "mean_sources": mean_src, "p_sources": signflip_p(list(ds.values()))}
        cells += [sg(mean_src), f"{pos}/{neg}", f"{sp}/{sn}"]
    L.append(name + " & " + " & ".join(cells) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
open(os.path.join(OUT, "tab_contrasts.tex"), "w").write("\n".join(L) + "\n")
json.dump(CONTRAST_OUT, open(os.path.join(R, "stats", "contrasts_by_source.json"), "w"), indent=1)

# ---------------- the three references on the same candidate set (CNN, IP masked)
REFX = [("Saliency", "Saliency"), ("SmoothGrad", "SmoothGrad"), ("IntegratedGradients", "IG, zero"),
        ("IG, data baseline", "IG, data"), ("DeepSHAP", "DeepSHAP"), ("KernelSHAP", "KernelSHAP")]
L = [r"\begin{tabular}{@{}lcc" + "c" * len(REFX) + r"@{}}", r"\toprule",
     r"Reference & used & chance & " + " & ".join(n for _, n in REFX) + r" \\",
     r" & fields & of $\FC$ & \multicolumn{" + str(len(REFX)) + r"}{c}{$\FC$ / AUROC} \\", r"\midrule"]
for rn, lab in (("accuracy", "Accuracy drop $>0.05$"), ("single floor", "Output, single null floor"), ("matched", "Output, matched control")):
    g = lambda ex, m: ms(r4["ref"].get(f"ip|cnn|{rn}|{ex}|{m}", {}), TASKS)
    L.append(f"{lab} & {g('Saliency', 'n_used'):.1f} & {f2(g('Saliency', 'chance'))} & " +
             " & ".join(f"{f2(g(ex, 'fc'))} / {f2(g(ex, 'auroc'))}" for ex, _ in REFX) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
open(os.path.join(OUT, "tab_refs.tex"), "w").write("\n".join(L) + "\n")

# ---------------- scope of the ranking result: saliency against attribution methods by model and input
DB = ["IG, data baseline", "DeepSHAP", "KernelSHAP"]
L = [r"\begin{tabular}{@{}llccccc@{}}", r"\toprule",
     r"Model and input & Data & Saliency & IG, zero & data baseline & Attention & $\Delta$ \\", r"\midrule"]
SCOPE = {}
for src in SRCS:
    ts = [t for t in TASKS if SOURCE[t] == src]
    if not ts:
        continue
    sa = mt(T("ip", "cnn", "Saliency", "auroc@0.2"), ts); ig = mt(T("ip", "cnn", "IntegratedGradients", "auroc@0.2"), ts)
    db = float(np.mean([mt(T("ip", "cnn", e, "auroc@0.2"), ts) for e in DB]))
    SCOPE[f"cnn_ip|{src}"] = (sa, ig, db)
    L.append(("Byte CNN, addresses masked" if src == SRCS[0] else "") + f" & {src} ({len(ts)}) & {f2(sa)} & {f2(ig)} & {f2(db)} & -- & {sg(sa - db)} \\\\")
tn = [t for t in TASKS if t in T("none", "cnn", "Saliency", "auroc@0.2")]
if tn:
    sa = ms(T("none", "cnn", "Saliency", "auroc@0.2"), tn); ig = ms(T("none", "cnn", "IntegratedGradients", "auroc@0.2"), tn)
    db = float(np.mean([ms(T("none", "cnn", e, "auroc@0.2"), tn) for e in DB]))
    SCOPE["cnn_none"] = (sa, ig, db)
    L.append(r"\addlinespace" + "\n" + f"Byte CNN, addresses visible & {len(tn)} tasks & {f2(sa)} & {f2(ig)} & {f2(db)} & -- & {sg(sa - db)} \\\\")
for v, lab in (("header_masked", "ET-BERT, header with addresses masked"), ("native", "ET-BERT, native encoding")):
    ks = [k for k in num if k.startswith("etbert|") and f"|{v}|Saliency" in k]
    if not ks:
        continue
    g = lambda ex: float(np.mean([num[k.replace("|Saliency", "|" + ex)]["auroc"] for k in ks]))
    sa, ig, at = g("Saliency"), g("IntegratedGradients"), g("Attention")
    SCOPE[f"etbert|{v}"] = (sa, ig, at)
    L.append(r"\addlinespace" + "\n" + f"{lab} & {len(ks)} task{'s' if len(ks) > 1 else ''} & {f2(sa)} & {f2(ig)} & -- & {f2(at)} & {sg(sa - ig)} \\\\")
ys = os.path.join(R, "stats", "yatc_summary.json")
if os.path.exists(ys):
    y = json.load(open(ys)); g = lambda ex: float(np.mean([y[t][f"{ex}|auroc"] for t in y]))
    sa, ig, db, at = g("Saliency"), g("IntegratedGradients"), g("IG, data baseline"), g("Attention")
    SCOPE["yatc"] = (sa, ig, db, at)
    L.append(r"\addlinespace" + "\n" + f"YaTC, addresses masked & {len(y)} tasks & {f2(sa)} & {f2(ig)} & {f2(db)} & {f2(at)} & {sg(sa - db)} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]
open(os.path.join(OUT, "tab_scope.tex"), "w").write("\n".join(L) + "\n")
json.dump(SCOPE, open(os.path.join(R, "stats", "scope.json"), "w"), indent=1)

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
L = [r"\begin{tabular}{@{}lccccc" + "c" * len(SX) + r"@{}}", r"\toprule",
     r"Task & $p$ & acc. & steps & chance & eff.-prop. rec. & " + " & ".join(SXN) + r" \\", r"\midrule"]
for data, p in SYN:
    rr = [x for x in rows if x["data"] == data and abs(x["p"] - p) < 1e-9 and x["model"] == "cnn"][0]
    ch = num.get(f"synth|{data}|{p}|cnn|Saliency", {}).get("chance")
    cells = []
    for ex in SX:
        if ex in rr["fc"]:
            cells.append(f"{rr['fc'][ex]:.2f}/{rr['recall'][ex]:.2f}")
        else:
            cells.append("--")
    orr = orc.get(f"synth|{data}|{p}", {}).get("recall")
    L.append(f"{SNAME[data]} & {p:.1f} & {rr['acc']:.2f} & {rr['best_step']:.0f} & {f2(ch)} & {f2(orr)} & " + " & ".join(cells) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
open(os.path.join(OUT, "tab_synth.tex"), "w").write("\n".join(L) + "\n")

# ---------------- ET-BERT
EB = [("ISCX 2", "header_masked", 1.00), ("ISCX 9 apps", "header_masked", 1.00), ("ISCX 9 apps", "native", 0.98),
      ("USTC 2", "header_masked", 0.99), ("USTC 9 fam.", "header_masked", 0.91)]
VN = {"header_masked": "header, IPs masked", "native": "native"}
L = [r"\begin{tabular}{@{}llccccccc@{}}", r"\toprule",
     r"Task & Input & acc. & chance & eff.-prop. rec. & Attention & Saliency & Integrated Gradients \\",
     r" & & & & & \multicolumn{3}{c}{$\FC$ / recall / AUROC} \\", r"\midrule"]
EBT = {"ISCX 2": "iscx2", "ISCX 9 apps": "iscx_vpn_apps", "USTC 2": "ustc2", "USTC 9 fam.": "ustc_malware"}
for t, v, acc in EB:
    ch = num[f"etbert|{t}|{v}|Attention"]["chance"]
    cells = []
    for ex in ("Attention", "Saliency", "IntegratedGradients"):
        x = num[f"etbert|{t}|{v}|{ex}"]
        cells.append(f"{x['fc']:.2f} / {x['recall']:.2f} / {x['auroc']:.2f}")
    orr = orc.get(f"etbert|{EBT[t]}|{v}", {}).get("recall")
    L.append(f"{t} & {VN[v]} & {acc:.2f} & {ch:.2f} & {f2(orr)} & " + " & ".join(cells) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
open(os.path.join(OUT, "tab_etbert.tex"), "w").write("\n".join(L) + "\n")

# ---------------- deletion
L = [r"\begin{tabular}{@{}lcccccc@{}}", r"\toprule",
     r" & \multicolumn{3}{c}{Synthetic CNN ($p=0.5$--$1.0$)} & \multicolumn{3}{c}{Real CNN (six tasks)} \\",
     r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
     r"Explainer & AOPC share & $\FC$ & recall & AOPC share & $\FC$ & recall \\", r"\midrule"]
for ex in CNN:
    if ex == "Occlusion (zero field)":
        continue
    a = e5.get(f"synthetic|cnn|{ex}"); b = e5.get(f"real|cnn|{ex}")
    cell = lambda r: (f"{r['share']:.2f} & {r['fc']:.2f} & {r['recall']:.2f}" if r else "-- & -- & --")
    L.append(f"{SH[ex]} & {cell(a)} & {cell(b)} \\\\")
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
    L = [r"\begin{tabular}{@{}lcclcccccc@{}}", r"\toprule",
         r"Task & acc. & chance & & Attention & Saliency & Grad\,$\times$\,Input & IG, zero & IG, data & eff.-prop. \\", r"\midrule"]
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
            ov = {"fc": 0.0, "recall": orc.get(f"yatc|{t}", {}).get("recall"), "auroc": 1.0}[m]
            L.append(f"{head} & {lab} & " + " & ".join(f2(mean(A[ex + '|' + m])) for ex in YX) + f" & {f2(ov)}" + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(OUT, "tab_yatc.tex"), "w").write("\n".join(L) + "\n")
    json.dump({t: {"used": dict(usedc[t]), "seeds": nseed[t], **{k: mean(v) for k, v in agg[t].items()}} for t in agg},
              open(os.path.join(R, "stats", "yatc_summary.json"), "w"), indent=1)
    print("yatc tasks", sorted(agg))
