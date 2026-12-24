"""Round-3 LaTeX tables and the training-length figure, from results_lib_v3.

Writes into OUT (default /home/user/ms/v2/r3): tab_real.tex, tab_synth.tex, tab_refop.tex,
tab_etbert.tex, tab_yatc.tex, fig_sweep.pdf, and numbers.json (values quoted in the text).
"""
import json, os, sys
import numpy as np
import pandas as pd
import results_lib_v3 as L

OUT = os.environ.get("OUT", "/home/user/ms/v2/r3")
os.makedirs(OUT, exist_ok=True)
CNN_EX = ["Saliency", "SmoothGrad", "IntegratedGradients", "Grad x Input", "Occlusion (zero field)", "DeepSHAP",
          "IG, data baseline", "KernelSHAP", "LIME"]
TREE_EX = ["Impurity (global)", "Gain (global)", "TreeSHAP path-dependent", "TreeSHAP interventional", "KernelSHAP", "LIME"]
SHORT = {"IntegratedGradients": "IG (zero)", "IG, data baseline": "IG (data)", "Occlusion (zero field)": "Occlusion",
         "Grad x Input": "Grad$\\times$Input", "TreeSHAP path-dependent": "TreeSHAP (path)",
         "TreeSHAP interventional": "TreeSHAP (interv.)", "Impurity (global)": "Impurity", "Gain (global)": "Gain",
         "Occlusion (global, v1)": "Occlusion"}
NUM = {}


def fmt(m, s=None, d=2):
    if m is None or (isinstance(m, float) and np.isnan(m)):
        return "--"
    return f"{m:.{d}f}" if s is None or np.isnan(s) else f"{m:.{d}f}\\,$\\pm$\\,{s:.{d}f}"


def cell(df, metric):
    v = df[metric].dropna()
    return fmt(v.mean()) if len(v) else "--"


def table_real(df, mask="ip"):
    d = df[df["mask"] == mask]
    tasks = [t for t in L.TASK_ORDER if t in set(d["task"])] + sorted(set(d["task"]) - set(L.TASK_ORDER))
    rows = []
    for fam, exs in (("cnn", CNN_EX), ("rf", TREE_EX), ("xgb", TREE_EX)):
        for ex in exs:
            s = d[(d.model == fam) & (d.explainer == ex)]
            if s.empty:
                continue
            per = []
            for t in tasks:
                st = s[s.task == t]
                per.append(f"{cell(st, 'fc')} / {cell(st, 'recall')}" if len(st) else "--")
            tm = s.groupby("task")[["fc", "chance", "recall", "auroc"]].mean()
            rows.append((fam, ex, per, tm.mean()))
            NUM[f"real|{mask}|{fam}|{ex}"] = {k: float(v) for k, v in tm.mean().items()}
    chance = [fmt(d[(d.model == "cnn") & (d.task == t)]["chance"].mean()) for t in tasks]
    L_ = ["\\begin{tabular}{@{}ll" + "c" * len(tasks) + "ccc@{}}", "\\toprule",
          "Model & Explainer & " + " & ".join(tasks) + " & FC & recall & AUROC \\\\",
          "& & \\multicolumn{" + str(len(tasks)) + "}{c}{FC / recall per task} & \\multicolumn{3}{c}{mean of tasks} \\\\",
          "\\midrule"]
    last = None
    for fam, ex, per, m in rows:
        if last and fam != last:
            L_.append("\\midrule")
        L_.append(f"{fam.upper() if fam != 'cnn' else 'CNN'} & {SHORT.get(ex, ex)} & " + " & ".join(per)
                  + f" & {fmt(m['fc'])} & {fmt(m['recall'])} & {fmt(m['auroc'])} \\\\")
        last = fam
    L_ += ["\\midrule", "CNN & chance level of FC & " + " & ".join(chance) + " & & & \\\\", "\\bottomrule", "\\end{tabular}"]
    open(os.path.join(OUT, f"tab_real_{mask}.tex"), "w").write("\n".join(L_) + "\n")


def table_synth(df):
    rows = []
    for data in ("binary", "winonly", "xor", "4class"):
        d = df[(df.data == data)]
        for p in sorted(d.p.unique()):
            s = d[d.p == p]
            for fam in ("cnn", "rf"):
                t = s[s.model == fam]
                if t.empty:
                    continue
                exs = CNN_EX + ["Occlusion (global, v1)"] if fam == "cnn" else TREE_EX
                vals = {ex: t[t.explainer == ex] for ex in exs if not t[t.explainer == ex].empty}
                acc = t.drop_duplicates("seed")["acc"].mean()
                steps = [x.get("best_step") for x in t.drop_duplicates("seed")["train"] if isinstance(x, dict)]
                used = t.drop_duplicates("seed")["used"].tolist()
                rows.append((data, p, fam, acc, np.mean(steps) if steps else np.nan, used, vals))
                for ex, v in vals.items():
                    NUM[f"synth|{data}|{p}|{fam}|{ex}"] = {k: float(v[k].mean()) for k in ("fc", "recall", "chance", "auroc")}
    open(os.path.join(OUT, "synth_rows.json"), "w").write(json.dumps(
        [{"data": a, "p": b, "model": c, "acc": e, "best_step": f, "used": g,
          "fc": {k: float(v["fc"].mean()) for k, v in h.items()},
          "recall": {k: float(v["recall"].mean()) for k, v in h.items()}} for a, b, c, e, f, g, h in rows], indent=1))
    ex_cols = ["Saliency", "SmoothGrad", "IntegratedGradients", "DeepSHAP", "IG, data baseline", "KernelSHAP", "LIME"]
    L_ = ["\\begin{tabular}{@{}lllcc" + "c" * len(ex_cols) + "@{}}", "\\toprule",
          "Task & $p$ & Model & acc. & steps & " + " & ".join(SHORT.get(e, e) for e in ex_cols) + " \\\\", "\\midrule"]
    for data, p, fam, acc, st, used, vals in rows:
        if fam != "cnn":
            continue
        L_.append(f"{data} & {p:.1f} & CNN & {fmt(acc)} & {st:.0f} & " + " & ".join(
            (f"{vals[e]['fc'].mean():.2f}/{vals[e]['recall'].mean():.2f}" if e in vals else "--") for e in ex_cols) + " \\\\")
    L_ += ["\\bottomrule", "\\end{tabular}"]
    open(os.path.join(OUT, "tab_synth.tex"), "w").write("\n".join(L_) + "\n")


def fig_sweep(sw):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    matplotlib.rcParams["pdf.fonttype"] = 42  # TrueType, no Type 3 fonts
    matplotlib.rcParams["ps.fonttype"] = 42
    if sw.empty:
        return
    exs = ["Saliency", "IntegratedGradients", "DeepSHAP", "IG, data baseline"]
    ps = sorted(sw.p.unique())
    fig, axes = plt.subplots(2, len(ps), figsize=(2.3 * len(ps), 4.2), sharex=True, sharey="row", squeeze=False)
    cols = ["#2a6fdb", "#e07a1f", "#3a9e5c", "#8c4fc4"]
    for j, p in enumerate(ps):
        s = sw[sw.p == p]
        for ex, c in zip(exs, cols):
            g = s[s.explainer == ex].groupby("steps")[["fc", "recall"]].mean()
            axes[0, j].plot(g.index, g["fc"], marker="o", ms=3, lw=1.5, color=c, label=SHORT.get(ex, ex))
            axes[1, j].plot(g.index, g["recall"], marker="o", ms=3, lw=1.5, color=c)
        ch = s.groupby("steps")["chance"].mean()
        axes[0, j].plot(ch.index, ch.values, ls="--", lw=1, color="grey", label="chance")
        axes[0, j].set_title(f"p = {p:.1f}", fontsize=9)
        axes[1, j].set_xscale("log"); axes[1, j].set_xlabel("training steps", fontsize=8)
        NUM[f"sweep|{p}"] = {ex: s[s.explainer == ex].groupby("steps")["fc"].mean().round(3).to_dict() for ex in exs}
    axes[0, 0].set_ylabel("false confidence", fontsize=8); axes[1, 0].set_ylabel("recall", fontsize=8)
    for a in axes.flat:
        a.tick_params(labelsize=7); a.set_ylim(-0.03, 1.03); a.grid(alpha=0.2)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=len(l), fontsize=7, frameon=False)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(OUT, "fig_sweep.pdf"))


def table_refop(rf):
    if rf.empty:
        return
    d = rf[rf["mask"] == "ip"]
    ops = ["packetdo", "cond_group", "cond_knn", "mean_fix", "zero_fix", "zero_mask"]
    names = {"packetdo": "\\pdo{}", "cond_group": "same-flow", "cond_knn": "kNN-cond.", "mean_fix": "mean, fixed",
             "zero_fix": "zero, fixed", "zero_mask": "zero mask"}
    L_ = ["\\begin{tabular}{@{}ll" + "c" * len(ops) + "@{}}", "\\toprule",
          "Model & Explainer & " + " & ".join(names[o] for o in ops) + " \\\\", "\\midrule"]
    for fam, exs in (("cnn", CNN_EX), ("rf", TREE_EX)):
        for ex in exs:
            vals = []
            for o in ops:
                s = d[(d.model == fam) & (d.explainer == ex) & (d.operator == o)]
                tm = s.groupby("task")[["fc", "recall"]].mean().mean() if len(s) else None
                vals.append(f"{tm['fc']:.2f}/{tm['recall']:.2f}" if tm is not None else "--")
                if tm is not None:
                    NUM[f"refop|{fam}|{ex}|{o}"] = {"fc": float(tm["fc"]), "recall": float(tm["recall"])}
            if any(v != "--" for v in vals):
                L_.append(f"{'CNN' if fam == 'cnn' else fam.upper()} & {SHORT.get(ex, ex)} & " + " & ".join(vals) + " \\\\")
        L_.append("\\midrule")
    L_[-1] = "\\bottomrule"
    L_.append("\\end{tabular}")
    open(os.path.join(OUT, "tab_refop.tex"), "w").write("\n".join(L_) + "\n")


def table_model(df, name, exs):
    if df.empty:
        return
    L_ = ["\\begin{tabular}{@{}llc" + "c" * len(exs) + "c@{}}", "\\toprule",
          "Task & Variant & acc. & " + " & ".join(exs) + " & chance \\\\", "\\midrule"]
    for (t, v), s in df.groupby(["task", "variant"]):
        acc = s.drop_duplicates("seed")["acc"].mean()
        vals = []
        for ex in exs:
            e = s[s.explainer == ex]
            vals.append(f"{e['fc'].mean():.2f}/{e['recall'].mean():.2f}/{e['auroc'].mean():.2f}" if len(e) else "--")
            NUM[f"{name}|{t}|{v}|{ex}"] = {k: float(e[k].mean()) for k in ("fc", "recall", "chance", "auroc")} if len(e) else None
        L_.append(f"{t} & {v} & {fmt(acc)} & " + " & ".join(vals) + f" & {fmt(s['chance'].mean())} \\\\")
    L_ += ["\\bottomrule", "\\end{tabular}"]
    open(os.path.join(OUT, f"tab_{name}.tex"), "w").write("\n".join(L_) + "\n")


if __name__ == "__main__":
    real = L.load_real()
    if not real.empty:
        table_real(real, "ip"); table_real(real, "none")
    syn = L.load_synth()
    if not syn.empty:
        table_synth(syn)
    fig_sweep(L.load_sweep())
    table_refop(L.load_refop())
    table_model(L.load_model("etbert/etbert_v3_*.json", "etbert", "etbert"), "etbert",
                ["Attention", "Saliency", "IntegratedGradients"])
    table_model(L.load_model("yatc/yatc_v3_*.json", "yatc", "yatc"), "yatc", ["Attention", "Saliency", "IntegratedGradients"])
    json.dump(NUM, open(os.path.join(OUT, "numbers.json"), "w"), indent=1)
    print("wrote", sorted(os.listdir(OUT)))
