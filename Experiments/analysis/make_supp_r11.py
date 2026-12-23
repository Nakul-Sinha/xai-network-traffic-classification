"""Round 11 supplementary (from make_supp_r10.py): the round-9 supplement plus
  S23  the full text of Sections 3-7 of the round-9 main paper (method, setup, results, threats, limitations),
       moved out when the main paper was shortened, with its tables that are no longer in the main paper; and
  S24  ITC-Net-blend-60 (data, per-run results, timestamp across scenarios), from SUPP_ITC (a .tex body);
  S25  field ordering against references rebuilt with every operator, from SUPP_REFOP (a .tex body).
Round 11 also renames S23 ("Extended method and results"), drops the paper's history from its introduction and
corrects the section numbers of the main paper quoted in S12, S15 and S20 (read from MAIN_AUX).

Cross-references: a label that the moved text defines is renamed S23:<label>; a reference to a float or section of
the new main paper becomes "Table N of the main paper" (numbers read from MAIN_AUX); "Supplementary Section Sx"
becomes "Section Sx". Citations are resolved against refs.bib with a reference list at the end.

Usage: python scripts/make_supp_r11.py SUPP_R9.tex OLD_MAIN.tex MAIN_AUX SUPP_ITC.tex SUPP_REFOP.tex OUT.tex
"""
import re, sys

supp_r9, old_main, main_aux, supp_itc, supp_refop, out = sys.argv[1:7]
S = open(supp_r9).read()
M = open(old_main).read()
aux = open(main_aux).read()

# numbers of the new main paper's labels
main_num = {m.group(1): m.group(2) for m in re.finditer(r"\\newlabel\{([^}]*)\}\{\{([^}]*)\}", aux)}

# 1. the moved text: Problem setting .. Results end, then Threats + Limitations
a = M.index(r"\section{Problem setting}")
b = M.index(r"\section{Discussion}")
c = M.index(r"\section{Threats to validity}")
d = M.index(r"\section{Conclusion}")
T = M[a:b] + M[c:d]
T = re.sub(r"%%[^\n]*\n", "", T)
# drop floats that stay in the main paper
KEEP_IN_MAIN = ("fig:pipeline", "tab:tasks", "tab:rules", "fig:rules", "tab:ts", "tab:tsgap", "tab:design")


def drop_float(text, env):
    out, i = [], 0
    for m in re.finditer(r"\\begin\{" + env + r"\}.*?\\end\{" + env + r"\}", text, re.S):
        lab = re.search(r"\\label\{([^}]*)\}", m.group(0))
        if lab and lab.group(1) in KEEP_IN_MAIN:
            out.append(text[i:m.start()]); i = m.end()
    out.append(text[i:])
    return "".join(out)


for env in ("figure", "table", "sidewaystable"):
    T = drop_float(T, env)
T = T.replace(r"\input{tables_v8/tab_controls_r8.tex}", "")  # the controls table is in the main paper
T = T.replace(r"\begin{sidewaystable}", r"\begin{table}[p]").replace(r"\end{sidewaystable}", r"\end{table}")
T = T.replace(r"\begin{table}[tbp]", r"\begin{table}[p]")
# headings one level down
T = T.replace(r"\subsection{", r"\subsubsection{").replace(r"\section{", r"\subsection{")
# labels defined here
own = set(re.findall(r"\\label\{([^}]*)\}", T))
T = re.sub(r"\\label\{([^}]*)\}", lambda m: r"\label{S23:" + m.group(1) + "}", T)


def ref(m):
    lab = m.group(1)
    if lab in own:
        return r"\ref{S23:" + lab + "}"
    if lab in main_num:
        return main_num[lab] + " of the main paper"
    raise KeyError(lab)


T = re.sub(r"\\ref\{([^}]*)\}", ref, T)
T = re.sub(r"Supplementary Sections? S", lambda m: m.group(0).replace("Supplementary ", ""), T)
# round 11: the limits of the summed scores, in the extended text too
for a_, b_ in ((r"higher than both the change size and length in each of the 35 runs and higher than every control in 32--33 of them.",
                r"higher than both the change size and length in each of the 35 runs and higher than every control in 32--33 of them. "
                r"These values are for summed byte scores; averaged within fields the same methods reach 0.71--0.73 and beat every "
                r"control in 22--24 of the 35 runs (Table~" + main_num["tab:controls"] + r" of the main paper)."),
               (r"On the fully connected model the picture is the same (Spearman 0.90--0.91 against",
                r"On the fully connected model the picture is the same (summed, Spearman 0.90--0.91 against"),
               (r"so the real-packet conclusions do not hinge on \pdo{}'s detectability.",
                r"so the false-confidence results on real packets do not hinge on \pdo{}'s detectability (for the ordering "
                r"result, see Section S25).")):
    assert T.count(a_) == 1, a_[:60]
    T = T.replace(a_, b_)
T = T.replace("Section~S", "Section~S")
moved = (r"\section{Extended method and results}" + "\n"
         "This section gives the problem setting, method, experimental setup, results, threats to validity and "
         "limitations in more detail than the main paper, with the tables that the main paper does not include. It covers "
         "the seven tasks from ISCX, USTC and VNAT; the ITC-Net-blend-60 audit is in Section~S24. References of the form "
         "``Table~N of the main paper'' point to the main paper; Section numbers S1--S25 point to this document.\n\n" + T)

itc = open(supp_itc).read()
refop = open(supp_refop).read()
# section numbers of the main paper quoted in the round-9 supplement
for a, b in ((r"Section~6.6 of the main text", "Section~" + main_num["sec:res-design"] + " of the main paper"),
             (r"(Section 8 of the main text)", "(Section " + main_num["sec:threats"] + " of the main paper)"),
             (r"the controls table of Section 6.5 of the main text", "Table~" + main_num["tab:controls"] + " of the main paper"),
             (r"Sections S12--S18 material moved from the main text", "Sections S12--S18 further analyses")):
    assert S.count(a) == 1, a
    S = S.replace(a, b)

# 2. preamble: citations and the macros the moved text uses
pre = (r"\usepackage[numbers,sort&compress]{natbib}" + "\n"
       r"\newcommand{\Nout}{N_{\mathrm{out}}}\newcommand{\Nacc}{N_{\mathrm{acc}}}\newcommand{\Ncs}{N_{\mathrm{cs}}}\newcommand{\Exc}{E}" + "\n"
       r"\usepackage{multirow,array}" + "\n")
S = S.replace(r"\begin{document}", pre + r"\begin{document}", 1)
old_intro = "Section S21 reproducibility and Section S22 controls that ignore the model and saliency weighted by byte spread."
assert S.count(old_intro) == 1
S = S.replace(old_intro, "Section S21 reproducibility, Section S22 controls that ignore the model and saliency weighted by byte spread, "
              "Section S23 an extended version of the method and results, Section S24 the ITC-Net-blend-60 audit, and "
              "Section S25 field ordering against references rebuilt with other operators.")
old_names = "vnat\\_apps = VNAT non-VPN applications."
if old_names in S:
    S = S.replace(old_names, old_names + " itc\\_apps = ITC-Net-blend-60, 16 Android applications (Section S24).", 1)
tail = r"\end{document}"
k = S.rindex(tail)
S = S[:k] + moved + "\n\n" + itc + "\n\n" + refop + "\n\n" + r"\clearpage" + "\n" + r"\bibliographystyle{elsarticle-num}" + "\n" + r"\bibliography{refs}" + "\n" + S[k:]
open(out, "w").write(S)
print("moved text:", len(T.split()), "words; own labels", len(own))
