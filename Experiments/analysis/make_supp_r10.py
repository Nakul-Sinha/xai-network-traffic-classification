"""Round 10 supplementary: the round-9 supplement plus
  S23  the full text of Sections 3-7 of the round-9 main paper (method, setup, results, threats, limitations),
       moved out when the main paper was shortened, with its tables that are no longer in the main paper; and
  S24  ITC-Net-blend-60 (data, per-run results, timestamp across scenarios), from SUPP_ITC (a .tex body).

Cross-references: a label that the moved text defines is renamed S23:<label>; a reference to a float or section of
the new main paper becomes "Table N of the main paper" (numbers read from MAIN_AUX); "Supplementary Section Sx"
becomes "Section Sx". Citations are resolved against refs.bib with a reference list at the end.

Usage: python scripts/make_supp_r10.py SUPP_R9.tex OLD_MAIN.tex MAIN_AUX SUPP_ITC.tex OUT.tex
"""
import re, sys

supp_r9, old_main, main_aux, supp_itc, out = sys.argv[1:6]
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
T = T.replace("Section~S", "Section~S")
moved = (r"\section{Full text of Sections 3--7 of the main paper (before shortening)}" + "\n"
         "The main paper was shortened to the length of a journal article. This section keeps, unchanged, the full "
         "text of its problem setting, method, experimental setup, results, threats to validity and limitations as "
         "they stood before the cut (the ITC-Net-blend-60 results added with the cut are in Section~S24), together with "
         "the tables that are no longer in the main paper. References of the form ``Table~N of the main paper'' point "
         "to the shortened main paper; Section numbers S1--S22 point to this document.\n\n" + T)

itc = open(supp_itc).read()

# 2. preamble: citations and the macros the moved text uses
pre = (r"\usepackage[numbers,sort&compress]{natbib}" + "\n"
       r"\newcommand{\Nout}{N_{\mathrm{out}}}\newcommand{\Nacc}{N_{\mathrm{acc}}}\newcommand{\Ncs}{N_{\mathrm{cs}}}\newcommand{\Exc}{E}" + "\n"
       r"\usepackage{multirow,array}" + "\n")
S = S.replace(r"\begin{document}", pre + r"\begin{document}", 1)
old_intro = "Section S21 reproducibility and Section S22 controls that ignore the model and saliency weighted by byte spread."
assert S.count(old_intro) == 1
S = S.replace(old_intro, "Section S21 reproducibility, Section S22 controls that ignore the model and saliency weighted by byte spread, "
              "Section S23 the full text of Sections 3--7 of the main paper before it was shortened, and Section S24 the "
              "ITC-Net-blend-60 audit.")
old_names = "vnat\\_apps = VNAT non-VPN applications."
if old_names in S:
    S = S.replace(old_names, old_names + " itc\\_apps = ITC-Net-blend-60, 16 Android applications (Section S24).", 1)
tail = r"\end{document}"
k = S.rindex(tail)
S = S[:k] + moved + "\n\n" + itc + "\n\n" + r"\clearpage" + "\n" + r"\bibliographystyle{elsarticle-num}" + "\n" + r"\bibliography{refs}" + "\n" + S[k:]
open(out, "w").write(S)
print("moved text:", len(T.split()), "words; own labels", len(own))
