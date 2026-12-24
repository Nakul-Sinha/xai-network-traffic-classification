"""Round 10: the TCP timestamp option across the capture scenarios of ITC-Net-blend-60.

Every application of ITC-Net-blend-60 was recorded in five scenarios (A-E) by different users with different
phones, Internet providers and dates. This script builds the sample like ts_v7.py (merged flows, at most cap/20
packets per flow, same inputs and random forest) and scores

  * the flow split (pcapio.flow_split_v3, five seeds), and
  * the scenario split: train on four scenarios and test on the fifth, for each held-out scenario, on the
    classes with at least MIN_SIDE packets on both sides,

by balanced accuracy (mean recall over classes), also on the test packets that carry the option.

Usage: DATA_ROOTS=... python realdata_v2/ts_scen_r10.py --tasks itc_apps --out FILE.json
"""
import argparse, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from realdata_v2 import run_real_v2 as R
from realdata_v2 import ts_v7 as V
from realdata_v2 import pcapio
from realdata_v2.ts_v6 import inputs

MIN_SIDE = 50
SCEN = re.compile(r"_([A-E])_\d+")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    idx = R._index_roots()
    res = {}
    for task in a.tasks.split(","):
        raws, y, fids, files_of, names = V.load(task, idx)
        T, X = inputs(raws); has = T[:, 0] > 0
        scen = np.array([SCEN.search(f).group(1) for f in files_of])
        res[f"{task}|meta"] = {
            "classes": names, "n": int(len(y)),
            "packets_by_class_scenario": {names[c]: {s: int(((y == c) & (scen == s)).sum()) for s in "ABCDE"}
                                          for c in range(len(names))},
            "option_share_by_class": {names[c]: float(has[y == c].mean()) for c in range(len(names))},
            "option_share_by_scenario": {s: float(has[scen == s].mean()) if (scen == s).any() else None for s in "ABCDE"}}
        for s in range(5):
            tr, te, _ = pcapio.flow_split_v3(y, fids, s)
            res[f"{task}|flow|{s}"] = V.score(X, y, tr, te, has, s)
        print(task, "flow", {k: round(np.mean([res[f'{task}|flow|{s}'][k] for s in range(5)]), 3) for k in V.KEYS}, flush=True)
        for held in "ABCDE":
            te_m = scen == held
            classes = [c for c in np.unique(y) if ((y == c) & te_m).sum() >= MIN_SIDE and ((y == c) & ~te_m).sum() >= MIN_SIDE]
            if len(classes) < 2:
                print(task, "scenario", held, "fewer than two classes", flush=True)
                continue
            m = np.isin(y, classes); ym = np.searchsorted(classes, y)
            tr, te = np.where(m & ~te_m)[0], np.where(m & te_m)[0]
            r = V.score(X, ym, tr, te, has, 0)
            r["classes"] = [names[c] for c in classes]
            res[f"{task}|scenario|{held}"] = r
            # the same classes under the flow split, like for like
            sub = np.where(m)[0]
            fl = []
            for s in range(5):
                tr2, te2, _ = pcapio.flow_split_v3(ym[sub], fids[sub], s)
                fl.append(V.score(X, ym, sub[tr2], sub[te2], has, s))
            res[f"{task}|scenario_flow|{held}"] = {k: float(np.mean([f[k] for f in fl])) for k in fl[0] if not isinstance(fl[0][k], list)}
            print(task, "held out", held, len(classes), "classes",
                  {k: round(r[k], 3) for k in V.KEYS}, "flow", {k: round(res[f'{task}|scenario_flow|{held}'][k], 3) for k in V.KEYS}, flush=True)
        json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
