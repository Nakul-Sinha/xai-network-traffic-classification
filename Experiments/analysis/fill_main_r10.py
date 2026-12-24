"""Round 10: fill the placeholders of main_v10.tex (shortened main paper) and write main.tex.

Usage: python scripts/fill_main_r10.py v2/main_v10.tex FILL.json v2/main.tex
FILL.json maps placeholder names (without %%) to LaTeX text; every placeholder must be given.
"""
import json, re, sys
src, fill, out = sys.argv[1:4]
s = open(src).read(); F = json.load(open(fill))
for k, v in F.items():
    s = s.replace("%%" + k + "%%", v)
left = re.findall(r"%%[A-Z0-9]+%%", s)
assert not left, left
open(out, "w").write(s)
