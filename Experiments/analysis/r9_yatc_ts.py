# Round 9: on the YaTC rerun files, the field with the largest excess and its ratio to the next field, per run.
# Usage: python analysis/r9_yatc_ts.py DIR_WITH_yatc_v5_JSON_FILES
import json, glob, sys, numpy as np
for f in sorted(glob.glob(sys.argv[1] + '/yatc_v5_*_seed*.json')):
    r = json.load(open(f)); k = [x for x in r if isinstance(r[x], dict) and 'gt' in r[x]]
    g = r[k[0]]['gt']; S = g['summary']; c = [x for x in g['fields'] if x in set(g['candidates'])]
    E = sorted(((S[x]['excess'], x) for x in c), reverse=True)
    used = [x for x in c if g['labels'][x] != 'unused']
    print(f.split('/')[-1][8:-5], 'model', k[0], 'acc', round(r[k[0]].get('test_acc', float('nan')), 3), 'top', E[0][1], round(E[0][0], 3), 'next', E[1][1], round(E[1][0], 4), 'ratio', round(E[0][0] / max(E[1][0], 1e-9), 1), 'ts used', 'tcp.ts' in used, 'n_used', len(used), 'n_unused', len(c) - len(used))
