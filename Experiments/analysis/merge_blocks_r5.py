"""Stack the mean-rule and sum-rule versions of a table (same header) into one tabular, with a labelled
block per rule. Usage: merge_blocks_r5.py OUT_TEX MEAN_TEX SUM_TEX [NCOLS]"""
import re, sys
out, fm, fs = sys.argv[1:4]
A, B = open(fm).read().splitlines(), open(fs).read().splitlines()
ncol = int(sys.argv[4]) if len(sys.argv) > 4 else len(re.search(r"\\begin\{tabular\}\{([^}]*)\}", A[0]).group(1).replace("@{}", "").replace("@{}", ""))
mid = lambda L: L.index(r"\midrule")
body = lambda L: L[mid(L) + 1:L.index(r"\bottomrule")]
lab = lambda t: rf"\multicolumn{{{ncol}}}{{@{{}}l}}{{\emph{{{t}}}}} \\"
L = A[:mid(A) + 1] + [lab("Byte scores averaged within fields (mean)")] + body(A) + [r"\midrule", lab("Byte scores summed within fields (sum)")] + body(B) + [r"\bottomrule", r"\end{tabular}"]
open(out, "w").write("\n".join(L) + "\n")
print(out, len(L))
