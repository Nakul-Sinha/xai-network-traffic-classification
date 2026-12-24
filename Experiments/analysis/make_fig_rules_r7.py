"""Round 7 results figure: AUROC of byte explainers under five pooling rules, with the length-only explainer.
Reads tables_v5/tab_agg_body.tex (the paper's Table of five rules) so the figure and the table cannot differ.
Usage: make_fig_rules_r7.py TAB_AGG_BODY OUT_PDF"""
import re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 8})
src, out = sys.argv[1], sys.argv[2]
rows, block, length = {}, None, {}
for ln in open(src):
    c = [x.strip() for x in ln.replace("\\\\", "").split("&")]
    if len(c) < 3:
        continue
    if c[0]:
        block = c[0]
    if "length only" in c[1]:
        length[block] = float(re.search(r"\{([0-9.]+)\}\s*$", c[2]).group(1)); continue
    try:
        rows[(block, c[1])] = [float(x) for x in c[2:7]]
    except ValueError:
        pass
RULES = ["mean", "sum", "max", "L2", "abs"]       # column order in the table
ORDER = ["mean", "max", "L2", "abs", "sum"]       # plotted from least to most length-dependent
LAB = {"mean": "mean", "max": "max", "L2": "L2", "abs": "|Σ|", "sum": "sum"}
COL = {"Saliency": "#257de0", "LIME": "#f47230", "IG (data)": "#00b894", "KernelSHAP": "#f2a600",
       "Attention": "#ee7fac", "IG (zero)": "#008a17"}
NAME = {"IG (data)": "IG, data baseline", "IG (zero)": "IG, zero baseline"}
panels = [("CNN, masked", "Byte CNN, addresses masked (7 tasks)", ["Saliency", "LIME", "IG (data)", "KernelSHAP"]),
          ("ET-BERT", "ET-BERT, header input (4 tasks)", ["Attention", "Saliency", "IG (zero)"])]
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8), sharey=True)
for ax, (blk, title, exs) in zip(axes, panels):
    xs = range(len(ORDER))
    ax.axhline(length[blk], color="#666666", lw=1.2, ls=(0, (4, 3)), zorder=1, label="length-only explainer")
    if blk != "CNN, masked":
        ax.text(-0.25, length[blk] + 0.012, "length-only explainer", color="#666666", va="bottom", ha="left", fontsize=7)
    for ex in exs:
        v = dict(zip(RULES, rows[(blk, ex)]))
        ys = [v[r] for r in ORDER]
        ax.plot(xs, ys, color=COL[ex], lw=2, marker="o", ms=5, mec="white", mew=1, zorder=3, label=NAME.get(ex, ex))
        if blk != "CNN, masked":  # labels sit well apart on this panel; the CNN panel uses a legend
            ax.text(len(ORDER) - 1 + 0.1, ys[-1], NAME.get(ex, ex), color="#191919", va="center", ha="left", fontsize=7)
    ax.set_xticks(list(xs)); ax.set_xticklabels([LAB[r] for r in ORDER])
    ax.set_xlim(-0.3, len(ORDER) - 1 + (0.3 if blk == "CNN, masked" else 1.6))
    if blk == "CNN, masked":
        ax.legend(loc="lower right", frameon=False, fontsize=7, handlelength=1.8)
    ax.set_title(title, fontsize=8, color="#191919", loc="left")
    ax.set_xlabel("rule for pooling byte scores into a field", color="#666666")
    ax.grid(axis="y", color="#e6e6e6", lw=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#999999")
    ax.tick_params(colors="#666666")
axes[0].set_ylabel("AUROC, used vs unused fields", color="#666666")
axes[0].set_ylim(0.45, 1.01)
fig.tight_layout()
fig.savefig(out)
print("wrote", out)
