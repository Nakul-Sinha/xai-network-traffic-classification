"""
Regenerate Figs. 1-4 of "Protocol-Valid Faithfulness Evaluation for ML-Based Network Traffic
Classifiers" at publication quality, directly from the committed result files.

    python figures/make_figures.py [--results-root PATH] [--out PATH] [--formats pdf,png]

Run from Experiments/ (or via `make figures`). By default it reads the result files of this
repository and writes into Experiments/figures/.

Every plotted number is read from the experiment JSONs (nothing is typed in by hand), so the
figures match Tables I and III and the text exactly. Output per figure: vector PDF and a
600 dpi PNG by default (`--formats pdf,eps,png,tif` adds EPS and LZW TIFF), each at its final
printed width.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import figstyle as S

PS = [0.5, 0.7, 0.9, 1.0]
PTAG = {0.5: "p05", 0.7: "p07", 0.9: "p09", 1.0: "p10"}
SEEDS = [0, 1, 2, 3, 4]


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def audit_file(root, p, seed):
    suf = "" if seed == 0 else f"_seed{seed}"
    return load(root / "Experiments" / "benchmark" / "results" / f"audit_{PTAG[p]}{suf}.json")


# --------------------------------------------------------------------------- Fig. 1
def fig1_operator_validity(root, out):
    d = load(root / "Experiments" / "e1_operator_validity" / "results" / "e1_results.json")
    pf, summ = d["per_field"], d["summary"]
    fields = list(pf)
    zm = np.array([pf[f]["zero_mask_valid_rate"] * 100 for f in fields])
    do = np.array([pf[f]["packet_do_valid_rate"] * 100 for f in fields])

    fig, ax = plt.subplots(figsize=(S.SINGLE_COL, 2.45))
    x = np.arange(len(fields))
    w = 0.40
    ax.bar(x - w / 2 - 0.01, zm, w, color=S.ORANGE, edgecolor="white", hatch="////",
           linewidth=0, label=f"Zero-masking, deletion default (macro "
                              f"{summ['zero_mask_macro_valid_rate'] * 100:.1f}%)")
    ax.bar(x + w / 2 + 0.01, do, w, color=S.BLUE, linewidth=0,
           label=f"PacketDO, ours (macro {summ['packet_do_macro_valid_rate'] * 100:.0f}%)")
    # label every zero or partially valid zero-mask bar, so a 0% bar does not read as missing
    for i, v in enumerate(zm):
        if v < 100:
            ax.annotate("0" if v == 0 else f"{v:.1f}", (x[i] - w / 2 - 0.01, v), xytext=(0, 1.5),
                        textcoords="offset points", ha="center", va="bottom", fontsize=7,
                        color=S.INK2 if v == 0 else S.INK)
    ax.set_xticks(x)
    ax.set_xticklabels(fields, rotation=55, ha="right", rotation_mode="anchor")
    ax.set_xlim(-0.6, len(fields) - 0.4)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("Protocol-valid counterfactuals (%)")
    ax.tick_params(axis="x", length=0, pad=2)
    fig.legend(loc="outside upper center", ncol=1, handlelength=1.6)
    return S.save(fig, out, "fig1_operator_validity",
                  "Fig. 1. Per-field protocol validity: zero-masking vs. PacketDO")


# --------------------------------------------------------------------------- Fig. 2
NEC_FIELDS = [("tcp.window", S.BLUE, "tcp.window (planted)"),
              ("ip.ttl", S.ORANGE, "ip.ttl (planted, redundant)"),
              ("tcp.sport", S.GREY, "tcp.sport (null control)")]
FAMS = [("cnn", "-", "o", "ByteCNN"), ("rf", "--", "s", "RandomForest")]


def _necessity_legend(fig):
    h = [Line2D([], [], color=c, lw=1.4) for _, c, _ in NEC_FIELDS]
    h += [Line2D([], [], color=S.INK2, ls=ls, marker=m, ms=4, lw=1.0,
                 mfc=S.INK2 if fam == "cnn" else "white", mew=1.0) for fam, ls, m, _ in FAMS]
    labels = [l for _, _, l in NEC_FIELDS] + [n for *_, n in FAMS]
    # column-major fill with ncol=2: fields in the left column, models in the right
    order = [0, 1, 2, 3, 4]
    fig.legend([h[i] for i in order], [labels[i] for i in order],
               loc="outside upper center", ncol=2, handlelength=2.2)


def fig2_necessity(root, out):
    """Mean +/- sd over the five seeds the text reports (Section 5.2)."""
    fig, ax = plt.subplots(figsize=(S.SINGLE_COL, 2.6))
    dodge = {"cnn": -0.008, "rf": 0.008}
    for fam, ls, mk, _ in FAMS:
        for fld, col, _ in NEC_FIELDS:
            vals = np.array([[audit_file(root, p, s)[fam]["N"][fld] for s in SEEDS] for p in PS])
            m, sd = vals.mean(1), vals.std(1, ddof=1)
            ax.errorbar(np.array(PS) + dodge[fam], m, yerr=sd, ls=ls, marker=mk, color=col,
                        lw=0.9 if fld == "tcp.sport" else 1.2, ms=4,
                        mfc=col if fam == "cnn" else "white", mew=1.0, elinewidth=0.7,
                        zorder=2 if fld == "tcp.sport" else 3)
    ax.axhline(0, color=S.INK2, lw=0.6, zorder=1)
    ax.set_xticks(PS)
    ax.set_xlim(0.47, 1.03)
    ax.set_ylim(-0.03, 0.56)
    ax.set_xlabel("Planting strength $p$")
    ax.set_ylabel("Interventional necessity $N(F)$")
    _necessity_legend(fig)
    return S.save(fig, out, "fig2_necessity",
                  "Fig. 2. Interventional necessity N(F), mean +/- sd over five seeds")


# --------------------------------------------------------------------------- Fig. 3
FC_METHODS = {
    "cnn": [("Saliency", "Saliency", S.BLUE, "o", "-"),
            ("IntegratedGradients", "Integrated Gradients", S.ORANGE, "s", "-"),
            ("DeepSHAP", "DeepSHAP", S.AQUA, "^", "-"),
            ("Occlusion", "Occlusion", S.YELLOW, "D", "-")],
    "rf": [("Impurity", "Impurity (Gini)", S.MAGENTA, "v", "--"),
           ("TreeSHAP", "TreeSHAP", S.GREEN, "p", "--")],
}


def fc_stats(root, fam, method):
    vals = np.array([[audit_file(root, p, s)[fam]["audit"][method]["false_confidence"]
                      for s in SEEDS] for p in PS])
    return vals.mean(1), vals.std(1, ddof=1), vals


def fig3_false_confidence(root, out):
    fig, axes = plt.subplots(1, 2, figsize=(S.SINGLE_COL, 2.75), sharey=True)
    handles, labels = [], []
    for ax, fam, title in zip(axes, ["cnn", "rf"], ["ByteCNN", "RandomForest"]):
        ms = FC_METHODS[fam]
        offs = np.linspace(-0.018, 0.018, len(ms)) if len(ms) > 1 else [0]
        for (key, lab, col, mk, ls), o in zip(ms, offs):
            m, sd, _ = fc_stats(root, fam, key)
            h = ax.errorbar(np.array(PS) + o, m, yerr=sd, ls=ls, marker=mk, color=col, lw=1.1,
                            ms=3.8, elinewidth=0.7)
            handles.append(h)
            labels.append(lab)
        ax.set_title(title, pad=3)
        ax.set_xticks(PS)
        ax.set_xticklabels(["0.5", "0.7", "0.9", "1.0"])
        ax.set_xlim(0.44, 1.06)
        ax.set_xlabel("Planting strength $p$")
    axes[0].set_ylim(-0.12, 1.0)
    axes[0].set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    axes[0].set_ylabel("False-confidence rate")
    axes[1].tick_params(labelleft=False)
    fig.legend(handles, labels, loc="outside upper center", ncol=3, handlelength=1.8,
               columnspacing=0.9)
    return S.save(fig, out, "fig3_false_confidence",
                  "Fig. 3. Explainer false-confidence rate vs. planting strength")


# --------------------------------------------------------------------------- Fig. 4
def fig4_threshold_sensitivity(root, out):
    d = load(root / "Experiments" / "realdata" / "results" / "fc_sensitivity.json")
    fig, axes = plt.subplots(1, 2, figsize=(S.DOUBLE_COL, 2.3), sharey=True)

    ax = axes[0]
    ax.plot(d["eps_acc_list"], d["fc_accuracy_only"], "-o", color=S.BLUE, ms=4,
            label="Accuracy-only criterion ($N_{\\mathrm{acc}} < \\epsilon_{\\mathrm{acc}}$)")
    ax.plot(d["eps_acc_list"], d["fc_dual_at_f1_0.005"], "--s", color=S.ORANGE, ms=4,
            mfc="white", mew=1.0,
            label="Dual criterion (also $N_{\\mathrm{F1}} < 0.005$)")
    ax.axvline(0.002, color=S.INK2, ls=":", lw=0.8, zorder=1)
    ax.annotate("cutoff used\nin the paper (0.002)", (0.002, 2.6), xytext=(4, 0),
                textcoords="offset points", fontsize=7, color=S.INK2, va="center")
    ax.set_xlabel("Accuracy-necessity cutoff $\\epsilon_{\\mathrm{acc}}$")
    ax.set_ylabel("False-confident features\namong TreeSHAP top 10")
    ax.set_title("Sweep of the accuracy cutoff", pad=3)
    ax.legend(loc="center right", bbox_to_anchor=(1.0, 0.62), handlelength=2.2)

    ax = axes[1]
    ax.plot(d["eps_f1_list"], d["fc_dual_vs_f1_at_acc_0.002"], "--s", color=S.ORANGE, ms=4,
            mfc="white", mew=1.0, label="Dual criterion ($N_{\\mathrm{acc}} < 0.002$)")
    ax.axvline(0.005, color=S.INK2, ls=":", lw=0.8, zorder=1)
    ax.annotate("F1 cutoff used\nin the paper (0.005)", (0.005, 5), xytext=(-4, 0),
                textcoords="offset points", fontsize=7, color=S.INK2, va="center", ha="right")
    ax.set_xlabel("F1-necessity cutoff $\\epsilon_{\\mathrm{F1}}$ (accuracy cutoff 0.002)")
    ax.set_title("Sweep of the F1 cutoff", pad=3)
    ax.legend(loc="upper left", handlelength=2.2)
    ax.tick_params(labelleft=True)

    for ax in axes:
        ax.set_xscale("log")
        ax.set_ylim(-0.5, 10.5)
        ax.set_yticks([0, 2, 4, 6, 8, 10])
        ax.grid(True, axis="y")
    return S.save(fig, out, "fig4_fc_threshold_sensitivity",
                  "Fig. 4. Threshold sensitivity of the real-data false-confidence count")


def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-root", type=Path, default=S.DEFAULT_RESULTS_ROOT)
    ap.add_argument("--out", type=Path, default=here)
    ap.add_argument("--formats", default=",".join(S.FORMATS),
                    help="comma-separated subset of pdf,eps,png,tif")
    a = ap.parse_args()
    S.FORMATS = tuple(f.strip() for f in a.formats.split(",") if f.strip())
    S.apply_style()
    made = []
    made += fig1_operator_validity(a.results_root, a.out)
    made += fig2_necessity(a.results_root, a.out)
    made += fig3_false_confidence(a.results_root, a.out)
    made += fig4_threshold_sensitivity(a.results_root, a.out)
    for p in made:
        print("wrote", p)


if __name__ == "__main__":
    main()
