"""Round-4 figure: the same CNN explainer outputs (real traffic, IP masked) scored against three references,
all on the same candidate fields. (a) false confidence, with each reference's own chance level; (b) AUROC.
Usage: python make_figs_v4.py RESULTS_DIR OUT_DIR   (reads RESULTS_DIR/stats/r4.json)"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
import matplotlib.pyplot as plt

res, out = sys.argv[1], sys.argv[2]
r4 = json.load(open(os.path.join(res, "stats", "r4.json")))
SHORT = {"Saliency": "Saliency", "SmoothGrad": "SmoothGrad", "IntegratedGradients": "IG (zero)",
         "Grad x Input": "Grad×Input", "Occlusion (zero field)": "Occlusion", "LIME": "LIME",
         "DeepSHAP": "DeepSHAP", "IG, data baseline": "IG (data)", "KernelSHAP": "KernelSHAP"}
ORDER = list(SHORT)
REFS = [("accuracy", "accuracy drop > 0.05", "#f47230"), ("single floor", "output, single null floor", "#6a4ce2"),
        ("matched", "output, matched control", "#257de0")]
SOURCE = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN",
          "ustc2": "USTC", "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT"}
def m(ref, ex, key):
    """Mean of source means (tasks of one source share captures)."""
    d = r4["ref"][f"ip|cnn|{ref}|{ex}|{key}"]
    by = {}
    for t, v in d.items():
        if v == v:
            by.setdefault(SOURCE[t], []).append(v)
    return float(np.mean([np.mean(v) for v in by.values()]))
fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 3.7), sharey=True)
y = np.arange(len(ORDER))[::-1]
for ax, key, xl, lim in ((a, "fc", "false confidence (mean of sources)", (0, 0.7)), (b, "auroc", "AUROC, used vs unused (mean of sources)", (0.4, 1.02))):
    for i, ex in enumerate(ORDER):
        xs = [m(r, ex, key) for r, _, _ in REFS]
        ax.plot([min(xs), max(xs)], [y[i]] * 2, color="#c8c8c8", lw=2, zorder=1)
    for r, lab, c in REFS:
        ax.scatter([m(r, ex, key) for ex in ORDER], y, s=42, color=c, edgecolor="white", lw=1.5, zorder=3, label=lab)
        if key == "fc":
            ch = m(r, "Saliency", "chance")
            ax.axvline(ch, color=c, ls="--", lw=1, alpha=0.8)
            ax.text(ch + 0.006, -0.45, f"chance {ch:.2f}", fontsize=6.5, color=c, ha="left",
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
    if key == "auroc":
        ax.axvline(0.5, color="#888888", ls=":", lw=1); ax.text(0.505, -0.45, "random ranking", fontsize=6.5, color="#555555")
    ax.set_xlabel(xl, fontsize=8); ax.set_xlim(*lim); ax.set_ylim(-0.6, len(ORDER) - 0.0)
    ax.tick_params(labelsize=7); ax.grid(axis="x", alpha=0.25)
a.set_yticks(y); a.set_yticklabels([SHORT[e] for e in ORDER], fontsize=8)
a.set_title("(a) False confidence and each reference's chance level", fontsize=9)
b.set_title("(b) Ranking of used above unused fields", fontsize=9)
h, l = a.get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, -0.01))
fig.tight_layout(rect=(0, 0.07, 1, 1))
os.makedirs(out, exist_ok=True)
fig.savefig(os.path.join(out, "fig_reference_tradeoff.pdf")); fig.savefig(os.path.join(out, "fig_reference_tradeoff.png"), dpi=110)
print({ex: [round(m(r, ex, "fc"), 2) for r, _, _ in REFS] + [round(m(r, ex, "auroc"), 2) for r, _, _ in REFS] for ex in ORDER})
