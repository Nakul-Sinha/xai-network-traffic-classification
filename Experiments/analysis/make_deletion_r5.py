"""Round 5 deletion table: share of the excess ordering's AOPC range, with false confidence and recall on the
disjoint half, for byte-explainer field orders under the mean and the sum rule (synthetic and real CNN).
Usage: make_deletion_r5.py E5_DIR OUT_TEX"""
import glob, json, os, sys
import numpy as np
d, out = sys.argv[1], sys.argv[2]
EX = ["Saliency", "SmoothGrad", "IntegratedGradients", "Grad x Input", "LIME", "DeepSHAP", "IG, data baseline", "KernelSHAP"]
SH = {"IntegratedGradients": "IG, zero baseline", "Grad x Input": r"Grad\,$\times$\,Input"}


def collect(kind):
    R = {}
    for f in sorted(glob.glob(os.path.join(d, f"e5v5_{kind}_*.json"))):
        c = json.load(open(f))["cnn"]; D = c["deletion"]["packetdo"]
        for rule, suf in (("mean", ""), ("sum", " [sum]")):
            for e in EX:
                k = e + suf
                if k not in D:
                    continue
                a = c["audit_halfA"].get(k, {})
                R.setdefault((rule, e), []).append((D[k]["share_of_oracle"], a.get("fc", np.nan), a.get("recall", np.nan)))
    return {k: np.nanmean(np.array(v, dtype=float), 0) for k, v in R.items()}, len(glob.glob(os.path.join(d, f"e5v5_{kind}_*.json")))


syn, ns = collect("synth"); real, nr = collect("real")
L = [r"\begin{tabular}{@{}lcccccccccc@{}}", r"\toprule",
     r" & \multicolumn{4}{c}{Synthetic CNN ($p=0.5$--$1.0$)} & \multicolumn{6}{c}{Real CNN (seven tasks)} \\",
     r"\cmidrule(lr){2-5}\cmidrule(lr){6-11}",
     r" & \multicolumn{2}{c}{mean order} & \multicolumn{2}{c}{sum order} & \multicolumn{3}{c}{mean order} & \multicolumn{3}{c}{sum order} \\",
     r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-8}\cmidrule(lr){9-11}",
     r"Explainer & share & $\FC$ & share & $\FC$ & share & $\FC$ & recall & share & $\FC$ & recall \\", r"\midrule"]
for e in EX:
    s1, s2, r1, r2 = syn.get(("mean", e)), syn.get(("sum", e)), real.get(("mean", e)), real.get(("sum", e))
    c = lambda x, n: " & ".join(f"{v:.2f}" for v in x[:n]) if x is not None else " & ".join(["--"] * n)
    L.append(f"{SH.get(e, e)} & {c(s1, 2)} & {c(s2, 2)} & {c(r1, 3)} & {c(r2, 3)} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L)); print("runs: synthetic", ns, "real", nr)
