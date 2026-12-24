"""Round 8: pair-count wording and unused-candidate note. Supplementary section on the second byte-level model (fully connected MLP), from analysis/r6_mlp.py output.
Usage: make_supp_mlp_r7.py R6_MLP_JSON OUT_TEX"""
import json, sys
import numpy as np
d = json.load(open(sys.argv[1])); M, C = d["mlp"], d["cnn_same_tasks"]
EX = ["Saliency", "SmoothGrad", "Grad x Input", "IntegratedGradients", "IG, data baseline", "DeepSHAP", "KernelSHAP", "LIME", "Occlusion (zero field)"]
NAME = {"Grad x Input": "Gradient $\\times$ input", "IntegratedGradients": "IG (zero baseline)", "IG, data baseline": "IG (data baseline)",
        "Occlusion (zero field)": "Occlusion (zero field)"}
TN = {"iscx_vpn_apps": "ISCX VPN apps", "iscx_nonvpn_apps": "ISCX non-VPN apps", "ustc_malware": "USTC malware", "vnat_apps": "VNAT apps"}
P = lambda S, k: S["pooled"].get(k, float("nan"))
B = lambda S, k: S["beats_length"].get(k, 0)
def tasks_of(S):
    return sorted(S["tasks"]) if isinstance(S["tasks"], (list, dict)) else []
def per(S, k):
    return S["tasks"][k] if isinstance(S["tasks"], dict) and k in S["tasks"] else {}
nM = sum(M["runs"].values()); nC = sum(C["runs"].values())
pairsM = P(M, "Saliency|-|n_pairs_eq") * nM; pairsC = P(C, "Saliency|-|n_pairs_eq") * nC
f2 = lambda x: f"{x:.2f}"
L = [r"\section{A second byte-level model: a fully connected network}",
     "To test whether the findings on the byte CNN depend on convolution, we trained a fully connected network on the same "
     "address-masked 80-byte windows (\\texttt{BYTE\\_ARCH=mlp} in \\texttt{realdata\\_v2/models\\_mc.py}: 80 inputs, "
     "hidden layers of 256 and 128 units with ReLU, no locality and no weight sharing) with the same early stopping "
     "(best epochs 13--65), on one task per source: ISCX VPN applications, ISCX non-VPN applications, USTC malware and "
     f"VNAT applications, three seeds each ({nM} runs). The reference, explainers and metrics are those of the CNN; "
     f"the CNN columns repeat its five-seed results on the same four tasks ({nC} runs). Values are means of source means; "
     "``$>$len'' is the number of tasks (of four) on which the explainer's AUROC exceeds that of the length-only explainer; "
     "concordance is the share of (used, unused) candidate pairs of equal length in which the used field is ranked first "
     f"(the share is computed per source and averaged over sources; there are {pairsM:.0f} such pairs over all MLP runs and "
     f"{pairsC:.0f} over the CNN runs on these tasks, and the controls table of Section 6.5 of the main text and Section S22 give the shares counted over all pairs).\n",
     f"The MLP reaches a mean test accuracy of {np.mean(list(per(M,'meta|-|acc').values()) or [np.nan]):.2f} "
     f"(CNN {np.mean(list(per(C,'meta|-|acc').values()) or [np.nan]):.2f}) and uses "
     f"{np.mean(list(per(M,'meta|-|n_used').values())):.1f} of {np.mean(list(per(M,'meta|-|n_cand').values())):.1f} candidates per run "
     f"(CNN {np.mean(list(per(C,'meta|-|n_used').values())):.1f}), which leaves only one to three unused candidates per MLP run, "
     "so its AUROC, concordance and false confidence rest on few unused fields. Field length predicts use about as well as for the CNN "
     f"(length-only AUROC {P(M,'length|-|auroc'):.2f} against {P(C,'length|-|auroc'):.2f}; false confidence "
     f"{P(M,'length|-|fc'):.2f} against {P(C,'length|-|fc'):.2f}).\n",
     r"\begin{longtable}{lcccccccc}", r"\caption{Ranking of used over unused candidates (AUROC, with tasks of four on which the explainer beats length) and false confidence, for the MLP and for the CNN on the same four tasks.}\label{tab:s-mlp}\\",
     r"\toprule",
     r" & \multicolumn{5}{c}{MLP} & \multicolumn{3}{c}{CNN (same tasks)} \\ \cmidrule(lr){2-6}\cmidrule(lr){7-9}",
     r"Explainer & mean & sum & $|\Sigma|$ & FC mean/sum & conc. & mean & sum & conc. \\", r"\midrule", r"\endhead"]
for e in EX:
    cell = lambda S, r: f"{P(S, f'{e}|{r}|auroc'):.2f} ({B(S, f'{e}|{r}')})"
    L.append(f"{NAME.get(e, e)} & {cell(M,'mean')} & {cell(M,'sum')} & {cell(M,'signed_sum')} & "
             f"{P(M, f'{e}|mean|fc'):.2f}/{P(M, f'{e}|sum|fc'):.2f} & {P(M, f'{e}|-|pairs_eq'):.2f} & "
             f"{cell(C,'mean')} & {cell(C,'sum')} & {P(C, f'{e}|-|pairs_eq'):.2f} \\\\")
L.append(f"Length only & \\multicolumn{{3}}{{c}}{{{P(M,'length|-|auroc'):.2f}}} & {P(M,'length|-|fc'):.2f} & -- & \\multicolumn{{2}}{{c}}{{{P(C,'length|-|auroc'):.2f}}} & -- \\\\")
L += [r"\bottomrule", r"\end{longtable}",
      r"\begin{longtable}{lcccccc}", r"\caption{Per task: test accuracy, used candidates, AUROC of the length-only explainer, and AUROC of saliency and of data-baseline Integrated Gradients under the mean and the sum (MLP / CNN).}\label{tab:s-mlp-task}\\",
      r"\toprule", r"Task & accuracy & used / cand. & length & saliency mean & saliency sum & IG-data mean / sum \\", r"\midrule", r"\endhead"]
for t in TN:
    g = lambda S, k: per(S, k).get(t, float("nan"))
    L.append(f"{TN[t]} & {g(M,'meta|-|acc'):.2f} / {g(C,'meta|-|acc'):.2f} & {g(M,'meta|-|n_used'):.1f} / {g(C,'meta|-|n_used'):.1f} of {g(M,'meta|-|n_cand'):.0f} & "
             f"{g(M,'length|-|auroc'):.2f} / {g(C,'length|-|auroc'):.2f} & {g(M,'Saliency|mean|auroc'):.2f} / {g(C,'Saliency|mean|auroc'):.2f} & "
             f"{g(M,'Saliency|sum|auroc'):.2f} / {g(C,'Saliency|sum|auroc'):.2f} & "
             f"{g(M,'IG, data baseline|mean|auroc'):.2f}, {g(M,'IG, data baseline|sum|auroc'):.2f} / {g(C,'IG, data baseline|mean|auroc'):.2f}, {g(C,'IG, data baseline|sum|auroc'):.2f} \\\\")
L += [r"\bottomrule", r"\end{longtable}"]
s_m, s_s = P(M, "Saliency|mean|auroc"), P(M, "Saliency|sum|auroc")
L.append("Two findings carry over from the CNN and one does not. Data-baseline Integrated Gradients, DeepSHAP and "
         f"KernelSHAP name almost no unused field under any rule (false confidence 0.00--0.03) and, with byte scores summed, "
         f"rank fields better than length on all four tasks (AUROC {min(P(M,e+'|sum|auroc') for e in ['IG, data baseline','DeepSHAP','KernelSHAP']):.2f}--"
         f"{max(P(M,e+'|sum|auroc') for e in ['IG, data baseline','DeepSHAP','KernelSHAP']):.2f}) and order every equal-length pair correctly. "
         f"The pooling rule again moves gradient saliency the most, from {s_m:.2f} under the mean to {s_s:.2f} under the sum. "
         f"Unlike on the CNN, however, summing does not rescue saliency on the MLP: its pooled AUROC stays below that of length under every rule "
         f"(it beats length on {B(M,'Saliency|sum')} of four tasks under the sum, against {B(C,'Saliency|sum')} for the CNN), "
         f"its mean-pooled AUROC is below 0.5, and on the ISCX non-VPN applications it ranks unused fields above used ones even when summed "
         f"({per(M,'Saliency|sum|auroc').get('iscx_nonvpn_apps', float('nan')):.2f}). "
         "So the claim that saliency's poor field ranking is an artefact of averaging holds for the CNN but not for this "
         "network; the weakness of raw gradient saliency is partly a property of the model it explains. Weighted by each byte's "
         "training spread, saliency reaches an AUROC of 0.86 under the mean and 0.99 under the sum on the MLP and beats length on "
         "all four tasks under the sum (Section S22), so the weakness lies in the raw gradient rather than in gradient methods.\n")
open(sys.argv[2], "w").write("\n".join(L) + "\n")
print("\n".join(L[-1:]))
