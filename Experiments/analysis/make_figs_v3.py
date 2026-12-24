"""Round-3 figures: (a) false confidence of the same CNN explainer outputs under three references,
(b) false confidence against recall on real traffic. Usage: python make_figs_v3.py RESULTS_DIR OUT_DIR"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
import matplotlib.pyplot as plt

res, out = sys.argv[1], sys.argv[2]
SHORT = {"Saliency": "Saliency", "SmoothGrad": "SmoothGrad", "IntegratedGradients": "IG (zero)",
         "Grad x Input": "Grad×Input", "Occlusion (zero field)": "Occlusion", "LIME": "LIME",
         "DeepSHAP": "DeepSHAP", "IG, data baseline": "IG (data)", "KernelSHAP": "KernelSHAP"}
ORDER = list(SHORT)
D = defaultdict(lambda: defaultdict(list))
for f in glob.glob(os.path.join(res, "real", "real_v3_*_ip_seed*.json")):
    r = json.load(open(f)); t = r["task"]; m = r["cnn"]
    for ex in ORDER:
        D[(ex, "acc")][t].append(m["audit_legacy"][ex]["fc_v1_acc"])
        D[(ex, "single")][t].append(m["audit_legacy"][ex]["fc_v2_unused"])
        D[(ex, "matched")][t].append(m["audit"][ex]["fc"])
        D[(ex, "recall")][t].append(m["audit"][ex]["recall"])
        D[(ex, "chance")][t].append(m["audit"][ex]["chance"])
tm = lambda k: float(np.mean([np.mean(v) for v in D[k].values()]))

fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 3.6), gridspec_kw={"width_ratios": [1.25, 1]})
cols = {"acc": "#f47230", "single": "#6a4ce2", "matched": "#257de0"}
labs = {"acc": "accuracy-based reference", "single": "single null floor, all fields", "matched": "matched control, candidates only"}
y = np.arange(len(ORDER))[::-1]
for i, ex in enumerate(ORDER):
    xs = [tm((ex, k)) for k in ("acc", "single", "matched")]
    a.plot([min(xs), max(xs)], [y[i]] * 2, color="#c8c8c8", lw=2, zorder=1)
for k in ("acc", "single", "matched"):
    a.scatter([tm((ex, k)) for ex in ORDER], y, s=42, color=cols[k], edgecolor="white", lw=1.5, zorder=3, label=labs[k])
a.axvline(tm(("Saliency", "chance")), color="#888888", ls="--", lw=1)
a.text(tm(("Saliency", "chance")) + 0.005, y[0] + 0.45, "chance level (matched)", fontsize=7, color="#555555")
a.set_yticks(y); a.set_yticklabels([SHORT[e] for e in ORDER], fontsize=8)
a.set_xlabel("false confidence (mean of six tasks)", fontsize=8); a.set_xlim(0, 0.55); a.set_ylim(-0.6, len(ORDER) - 0.1)
a.tick_params(labelsize=7); a.grid(axis="x", alpha=0.25)
a.legend(fontsize=7, frameon=True, framealpha=0.95, edgecolor="none", loc="lower right")
a.set_title("(a) Same explainer outputs, three references", fontsize=9)

SENS = {"Saliency", "SmoothGrad"}
DATA = {"DeepSHAP", "IG, data baseline", "KernelSHAP"}
for ex in ORDER:
    c = "#f47230" if ex in SENS else "#257de0" if ex in DATA else "#7f7f7f"
    xr, yf = tm((ex, "recall")), tm((ex, "matched"))
    b.scatter(xr, yf, s=46, color=c, edgecolor="white", lw=1.5, zorder=3)
    dx, dy, ha = 0.008, 0.006, "left"
    if ex in ("SmoothGrad",): dy = 0.012
    if ex in ("Saliency",): dy = -0.016
    if ex in ("IG, data baseline",): dy = -0.014
    if ex in ("DeepSHAP",): dy = 0.008
    if ex in ("Grad x Input",): dx, ha = -0.008, "right"
    if ex in ("IntegratedGradients",): dy = 0.008
    b.text(xr + dx, yf + dy, SHORT[ex], fontsize=7, ha=ha, va="center", color="#333333")
b.axhline(tm(("Saliency", "chance")), color="#888888", ls="--", lw=1)
b.text(0.505, tm(("Saliency", "chance")) + 0.008, "chance level of false confidence", fontsize=7, color="#555555")
b.set_xlim(0.5, 0.92); b.set_ylim(-0.01, 0.34)
b.set_xlabel("recall of used fields", fontsize=8); b.set_ylabel("false confidence", fontsize=8)
b.tick_params(labelsize=7); b.grid(alpha=0.25)
from matplotlib.lines import Line2D
hd = [Line2D([], [], marker="o", ls="", color="#f47230", label="sensitivity (gradient)"),
      Line2D([], [], marker="o", ls="", color="#257de0", label="data-baseline attribution"),
      Line2D([], [], marker="o", ls="", color="#7f7f7f", label="other")]
b.legend(handles=hd, fontsize=7, frameon=False, loc="lower right")
b.set_title("(b) Byte CNN, real traffic, IP masked", fontsize=9)
fig.tight_layout()
os.makedirs(out, exist_ok=True)
fig.savefig(os.path.join(out, "fig_reference_tradeoff.pdf"))
fig.savefig(os.path.join(out, "fig_reference_tradeoff.png"), dpi=110)
print({ex: (round(tm((ex, "acc")), 2), round(tm((ex, "single")), 2), round(tm((ex, "matched")), 2), round(tm((ex, "recall")), 2)) for ex in ORDER})
