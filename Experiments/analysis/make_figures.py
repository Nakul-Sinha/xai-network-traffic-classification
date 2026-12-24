"""Figures for manuscript v2, built from the result JSONs in results_v2."""
import glob, json, os, re, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = "/home/user/results_v2"
OUT = "/home/user/ms/v2/figures"
C = {"blue": "#257de0", "orange": "#f47230", "aqua": "#00b894", "violet": "#6a4ce2"}
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "serif", "font.size": 8.5, "axes.edgecolor": TXT2, "axes.labelcolor": TXT,
                     "xtick.color": TXT2, "ytick.color": TXT2, "axes.spines.top": False,
                     "axes.spines.right": False, "pdf.fonttype": 42, "lines.linewidth": 2})
PS = [0.5, 0.7, 0.9, 1.0]


def load(pattern):
    return [json.load(open(f)) for f in sorted(glob.glob(pattern))]


def fig_synthetic():
    rows = {}
    for p, tag in zip(PS, ["p05", "p07", "p09", "p10"]):
        rs = load(f"{R}/synthetic/audit_v2_{tag}_seed*.json")
        for fam, keys in [("cnn", ["Saliency", "IntegratedGradients", "DeepSHAP", "Occlusion (global, v1)"]),
                          ("rf", ["Impurity (global)", "TreeSHAP path-dependent"])]:
            for k in keys:
                v2 = [r[fam]["audit"][k]["fc_v2_unused"] for r in rs]
                v1 = [r[fam]["audit"][k]["fc_v1_acc"] for r in rs]
                rows.setdefault((fam, k, "v2"), []).append((np.mean(v2), np.std(v2, ddof=1)))
                rows.setdefault((fam, k, "v1"), []).append((np.mean(v1), np.std(v1, ddof=1)))
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.6), sharey=True)
    specs = [
        (axes[0], "Byte CNN", [("cnn", "Saliency", "v2", "Saliency", C["blue"], "o", "-"),
                                ("cnn", "IntegratedGradients", "v2", "Integrated Gradients", C["orange"], "s", "-"),
                                ("cnn", "DeepSHAP", "v2", "DeepSHAP", C["aqua"], "^", "-"),
                                ("cnn", "Occlusion (global, v1)", "v2", "Occlusion", C["violet"], "D", "-")]),
        (axes[1], "Random forest", [("rf", "Impurity (global)", "v2", "Impurity", C["blue"], "o", "-"),
                                     ("rf", "TreeSHAP path-dependent", "v2", "TreeSHAP", C["orange"], "s", "-"),
                                     ("rf", "TreeSHAP path-dependent", "v1", "TreeSHAP, accuracy-based\nground truth", C["orange"], "s", "--")]),
    ]
    for ax, title, series in specs:
        ends = []
        for fam, k, d, lab, col, m, ls in series:
            mu = np.array([x[0] for x in rows[(fam, k, d)]]); sd = np.array([x[1] for x in rows[(fam, k, d)]])
            ax.fill_between(PS, np.clip(mu - sd, 0, 1), np.clip(mu + sd, 0, 1), color=col, alpha=0.10, lw=0)
            ax.plot(PS, mu, ls, color=col, marker=m, ms=5, mfc=col if ls == "-" else "white", mec=col, mew=1.5)
            ends.append([mu[-1], lab])
        # direct labels at the right end, nudged apart
        ends.sort()
        ys = [e[0] for e in ends]
        for i in range(1, len(ys)):
            ys[i] = max(ys[i], ys[i - 1] + 0.085)
        for (y0, lab), y in zip(ends, ys):
            ax.annotate(lab, (1.0, y0), xytext=(1.03, y), textcoords="data", va="center", fontsize=7.5, color=TXT,
                        annotation_clip=False)
        ax.set_title(title, fontsize=9, color=TXT, loc="left")
        ax.set_xticks(PS); ax.set_xlim(0.47, 1.0); ax.set_ylim(-0.03, 1.0)
        ax.set_xlabel("planting strength $p$")
        ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    axes[0].set_ylabel("false confidence")
    fig.subplots_adjust(left=0.08, right=0.83, wspace=0.62, bottom=0.18, top=0.88)
    fig.savefig(f"{OUT}/fig_synthetic_fc.pdf")
    plt.close(fig)


def fig_gt_definition():
    """Paired dots: FC under accuracy-based vs output-level ground truth, per setting."""
    items = []
    def add(label, files, fam, expl):
        rs = load(files)
        v1 = np.mean([r[fam]["audit"][expl]["fc_v1_acc"] for r in rs]); v2 = np.mean([r[fam]["audit"][expl]["fc_v2_unused"] for r in rs])
        items.append((label, v1, v2))
    add("ISCX 2-class, CNN Saliency", f"{R}/real_relabel/real_v2_iscx2_ip_seed*.json", "cnn", "Saliency")
    add("ISCX 2-class, CNN DeepSHAP", f"{R}/real_relabel/real_v2_iscx2_ip_seed*.json", "cnn", "DeepSHAP")
    add("ISCX 2-class, RF TreeSHAP", f"{R}/real_relabel/real_v2_iscx2_ip_seed*.json", "rf", "TreeSHAP path-dependent")
    add("ISCX 9 apps, RF TreeSHAP", f"{R}/real_relabel/real_v2_iscx_vpn_apps_ip_seed*.json", "rf", "TreeSHAP path-dependent")
    add("USTC 9 families, RF Impurity", f"{R}/real_relabel/real_v2_ustc_malware_ip_seed*.json", "rf", "Impurity (global)")
    add("Synthetic p=0.9, RF TreeSHAP", f"{R}/synthetic/audit_v2_p09_seed*.json", "rf", "TreeSHAP path-dependent")
    add("CIC flows, RF TreeSHAP", f"{R}/flow/flow_v2_cicids_seed*.json", "rf", "TreeSHAP path-dependent")
    add("CIC flows, XGBoost Gain", f"{R}/flow/flow_v2_cicids_seed*.json", "xgb", "Gain (global)")
    items = items[::-1]
    fig, ax = plt.subplots(figsize=(4.6, 2.9))
    for i, (lab, v1, v2) in enumerate(items):
        ax.plot([v2, v1], [i, i], color="#bdbdbd", lw=1.5, zorder=1)
        ax.scatter([v1], [i], s=36, color=C["orange"], zorder=3, edgecolor="white", linewidth=1)
        ax.scatter([v2], [i], s=36, color=C["blue"], zorder=3, edgecolor="white", linewidth=1, marker="s")
    ax.set_yticks(range(len(items))); ax.set_yticklabels([x[0] for x in items], fontsize=7.5)
    ax.set_xlim(-0.03, 1.05); ax.set_xlabel("false confidence")
    ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.scatter([], [], s=36, color=C["orange"], label="accuracy-based ground truth (submitted version)")
    ax.scatter([], [], s=36, color=C["blue"], marker="s", label="output-level ground truth (this paper)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.35, 1.2), frameon=False, fontsize=7.5, ncol=1)
    fig.subplots_adjust(left=0.43, right=0.97, bottom=0.15, top=0.84)
    fig.savefig(f"{OUT}/fig_gt_definition.pdf")
    plt.close(fig)


def fig_deletion():
    """Each point: one explainer in one setting. x = FC (v2), y = deletion AOPC as share of oracle (PacketDO)."""
    fc_src = {"synth_p05": ("synthetic/audit_v2_p05", "cnn"), "synth_p07": ("synthetic/audit_v2_p07", "cnn"),
              "synth_p09": ("synthetic/audit_v2_p09", "cnn"), "synth_p10": ("synthetic/audit_v2_p10", "cnn"),
              "real_iscx2": ("real_relabel/real_v2_iscx2_ip", "cnn"), "real_iscx_vpn_apps": ("real_relabel/real_v2_iscx_vpn_apps_ip", "cnn"),
              "real_ustc2": ("real_relabel/real_v2_ustc2_ip", "cnn"), "real_ustc_malware": ("real_relabel/real_v2_ustc_malware_ip", "cnn")}
    pts = {"synthetic": [], "real": []}
    for cell, (src, fam) in fc_src.items():
        e5 = load(f"{R}/e5/e5v2_{cell}_*seed*.json")
        au = load(f"{R}/{src}_seed*.json")
        for expl in ["Saliency", "IntegratedGradients", "DeepSHAP"]:
            if expl not in e5[0][fam]["deletion"]["packetdo"]:
                continue
            na = []
            for r in e5:
                d = r[fam]["deletion"]["packetdo"]; o, rd = d["ORACLE"]["aopc_out"], d["RANDOM"]["aopc_out"]
                if o - rd > 1e-6:
                    na.append((d[expl]["aopc_out"] - rd) / (o - rd))
            fc = np.mean([a[fam]["audit"][expl]["fc_v2_unused"] for a in au])
            pts["synthetic" if cell.startswith("synth") else "real"].append((fc, np.mean(na)))
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    for k, col, m in [("synthetic", C["blue"], "o"), ("real", C["orange"], "s")]:
        x, y = zip(*pts[k])
        ax.scatter(x, y, s=34, color=col, marker=m, edgecolor="white", linewidth=1, zorder=3, label=f"{k} cells")
    ax.axhline(1.0, color=TXT2, lw=0.8, ls=":"); ax.text(0.01, 1.015, "oracle ordering", fontsize=7, color=TXT2)
    ax.set_xlim(-0.03, 0.85); ax.set_ylim(0.4, 1.12)
    ax.set_xlabel("false confidence (output-level ground truth)"); ax.set_ylabel("deletion AOPC, share of oracle")
    ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    fig.subplots_adjust(left=0.17, right=0.97, bottom=0.17, top=0.95)
    fig.savefig(f"{OUT}/fig_deletion_vs_fc.pdf")
    plt.close(fig)
    return pts


if __name__ == "__main__":
    fig_synthetic(); fig_gt_definition(); pts = fig_deletion()
    print({k: [(round(a, 2), round(b, 2)) for a, b in v] for k, v in pts.items()})
