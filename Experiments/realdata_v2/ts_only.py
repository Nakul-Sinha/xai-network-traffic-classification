"""Round 5: how much of each task the TCP timestamp option alone solves.

For each task and seed (same flow-grouped split as run_real_v2), a random forest is trained on features of the
timestamp option only (presence, TSval, TSecr) and, as references, on the full 18-feature header set and on the
header set without the timestamp. Reports test accuracy beside the majority-class rate, and the share of packets
that carry the option.

Usage: CACHE=... python realdata_v2/ts_only.py --tasks iscx2,iscx_vpn_apps --seeds 0,1,2,3,4 --out FILE.json
"""
import argparse, json, os, pickle, sys
import numpy as np
from sklearn.ensemble import RandomForestClassifier
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from realdata_v2 import pcapio, fieldmap as FM
from realdata_v2.run_real_v2 import CACHE, prep


def ts_features(raw):
    m = FM.region_map(raw, max(len(raw), 80))
    idx = np.where(m == FM.RID["tcp.ts"])[0]
    if len(idx) < 4:
        return [0, -1, -1]
    b = bytes(raw[idx[0]:idx[0] + 8])  # the region is TSval; TSecr follows it
    return [1, int.from_bytes(b[:4], "big"), int.from_bytes(b[4:8], "big")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--seeds", default="0,1,2,3,4")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = {}
    for task in a.tasks.split(","):
        path = os.path.join(CACHE, f"{task}_v3.pkl")
        if not os.path.exists(path):
            prep(task)
        d = pickle.load(open(path, "rb"))
        raws, y, fids = d["raws"], d["y"], d["fids"]
        T = np.array([ts_features(r) for r in raws], dtype=np.float64)
        F = FM.feature_matrix(raws, "ip")
        ts_cols = [i for i, nm in enumerate(FM.FEATURES) if FM.FEATURE_TO_FIELD.get(nm, nm) == "tcp.ts"]
        keep = [i for i in range(F.shape[1]) if i not in ts_cols]
        for s in [int(x) for x in a.seeds.split(",")]:
            tr, te, _ = pcapio.flow_split_v3(y, fids, s)
            maj = float(np.max(np.bincount(y[te])) / len(te))
            out = {"majority": maj, "ts_share": float(T[:, 0].mean()), "n_test": int(len(te))}
            for nm, X in (("ts_only", T), ("all_header", F), ("header_without_ts", F[:, keep])):
                rf = RandomForestClassifier(n_estimators=200, max_depth=12, n_jobs=1, random_state=s).fit(X[tr], y[tr])
                out[nm] = float((rf.predict(X[te]) == y[te]).mean())
            res[f"{task}|{s}"] = out
            print(task, s, {k: round(v, 3) if isinstance(v, float) else v for k, v in out.items()}, flush=True)
    json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
