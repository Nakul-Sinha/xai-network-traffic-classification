"""Round 6: the TCP timestamp option against the header, like for like, and across captures.

Inputs (random forest, 200 trees, depth 12, as in ts_only.py):
  presence      whether the packet carries the timestamp option
  tsval, tsecr  TSval or TSecr alone (0 and -1 when absent, with presence implied by -1)
  option        presence, TSval and TSecr
  header        the 18 parsed header features of the paper's tree models (TSval is one of them)
  header_option the header plus presence and TSecr, so it sees the whole option
  header_no_ts  the header without TSval
Splits:
  flow          the paper's flow-grouped split (pcapio.flow_split_v3), five seeds
  capture       for classes with at least two capture files, the files are split into two groups
                (alternating in sorted order); train on one group and test on the other, both directions,
                three forest seeds each. Classes with one capture are left out of this split.
Tasks: the paper's ISCX, USTC and VNAT tasks, plus iscx_vpn_nonvpn (every capture of the nine VPN and the
eleven non-VPN applications pooled into two classes, 5,000 packets per class).
Reports accuracy on all test packets and on test packets that carry the option, beside the majority rate.

Usage: DATA_ROOTS=... python realdata_v2/ts_v6.py --tasks iscx_vpn_apps,iscx_vpn_nonvpn --out FILE.json
"""
import argparse, json, os, sys
import numpy as np
from sklearn.ensemble import RandomForestClassifier
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from realdata_v2 import pcapio, fieldmap as FM
from realdata_v2 import run_real_v2 as R


def ts_features(raw):
    m = FM.region_map(raw, max(len(raw), 80))
    idx = np.where(m == FM.RID["tcp.ts"])[0]
    if len(idx) < 4:
        return [0, -1, -1]
    b = bytes(raw[idx[0]:idx[0] + 8])  # the region is TSval; TSecr follows it
    return [1, int.from_bytes(b[:4], "big"), int.from_bytes(b[4:8], "big")]


def task_spec(task, idx):
    if task == "iscx_vpn_nonvpn":
        vpn = sorted({f for fs in R.TASKS["iscx_vpn_apps"]["classes"].values() for f in fs})
        non = sorted({f for fs in R._resolve_patterns("iscx_nonvpn_apps", idx)["classes"].values() for f in fs})
        return {"cap": 5000, "classes": {"vpn": vpn, "nonvpn": non}}
    if task in R.PATTERN_TASKS:
        return R._resolve_patterns(task, idx)
    return R.TASKS[task]


def load(task, idx, seed=0):
    """Like pcapio.load_classes (cap per class, at most cap/20 packets per flow, classes need ten flows and
    200 packets), but keeps the capture file of every packet; a flow is a 5-tuple within one file."""
    t = task_spec(task, idx)
    rng = np.random.default_rng(seed)
    raws, ys, fids, files_of, names, flow_ids = [], [], [], [], [], {}
    for nm, files in t["classes"].items():
        pool, keys, fidx = [], [], []
        for j, fn in enumerate(files):
            p = idx.get(fn)
            if p is None:
                raise FileNotFoundError(f"{task}/{nm}: {fn}")
            pk, kk = pcapio.scan_file(p)
            pool += pk; keys += [(fn, k) for k in kk]; fidx += [j] * len(pk)
        cap, per, take = t["cap"], {}, []
        for i in rng.permutation(len(pool)):
            if len(take) >= cap:
                break
            if per.get(keys[i], 0) >= max(1, cap // 20):
                continue
            per[keys[i]] = per.get(keys[i], 0) + 1; take.append(i)
        if len(take) < 200 or len(per) < 10:
            print(f"[{task}] drop {nm}: {len(take)} packets, {len(per)} flows", flush=True)
            continue
        c = len(names); names.append(nm)
        for i in sorted(take):
            raws.append(pool[i]); ys.append(c); files_of.append(f"{nm}/{files[fidx[i]]}")
            fids.append(flow_ids.setdefault((c, keys[i]), len(flow_ids)))
        print(f"[{task}] {nm}: {len(take)} packets, {len(per)} flows, {len(set(fidx[i] for i in take))} captures", flush=True)
    return raws, np.array(ys), np.array(fids), np.array(files_of), names


def inputs(raws):
    T = np.array([ts_features(r) for r in raws], dtype=np.float64)
    F = FM.feature_matrix(raws, "ip")
    ts_cols = [i for i, nm in enumerate(FM.FEATURES) if FM.FEATURE_TO_FIELD.get(nm, nm) == "tcp.ts"]
    keep = [i for i in range(F.shape[1]) if i not in ts_cols]
    return T, {"presence": T[:, :1], "tsval": T[:, 1:2], "tsecr": T[:, 2:3], "option": T, "header": F,
               "header_option": np.hstack([F, T[:, [0, 2]]]), "header_no_ts": F[:, keep]}


def score(X, y, tr, te, has, seed):
    out = {}
    for nm, A in X.items():
        rf = RandomForestClassifier(n_estimators=200, max_depth=12, n_jobs=1, random_state=seed).fit(A[tr], y[tr])
        pr = rf.predict(A[te])
        out[nm] = float((pr == y[te]).mean())
        h = has[te]
        out[nm + "@option"] = float((pr[h] == y[te][h]).mean()) if h.any() else float("nan")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--seeds", default="0,1,2,3,4")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    idx = R._index_roots()
    res = {}
    for task in a.tasks.split(","):
        raws, y, fids, files, names = load(task, idx)
        T, X = inputs(raws)
        has = T[:, 0] > 0
        meta = {"classes": names, "n": int(len(y)), "option_share": float(has.mean()),
                "option_share_by_class": {names[c]: float(has[y == c].mean()) for c in range(len(names))}}
        for s in [int(x) for x in a.seeds.split(",")]:
            tr, te, _ = pcapio.flow_split_v3(y, fids, s)
            r = score(X, y, tr, te, has, s)
            r.update(majority=float(np.bincount(y[te]).max() / len(te)), option_share_test=float(has[te].mean()),
                     n_test=int(len(te)))
            res[f"{task}|flow|{s}"] = r
            print(task, "flow", s, {k: round(v, 3) for k, v in r.items() if isinstance(v, float)}, flush=True)
        # capture split: classes with at least two captures in the sample
        cls_files = {c: sorted(set(files[y == c])) for c in range(len(names))}
        multi = [c for c, fs in cls_files.items() if len(fs) >= 2]
        meta["capture_classes"] = [names[c] for c in multi]
        if len(multi) >= 2:
            grp = np.full(len(y), -1)
            for c in multi:
                for j, fn in enumerate(cls_files[c]):
                    grp[files == fn] = j % 2
            ym = np.full(len(y), -1)
            remap = {c: k for k, c in enumerate(multi)}
            for c in multi:
                ym[y == c] = remap[c]
            for d, (g_tr, g_te) in enumerate(((0, 1), (1, 0))):
                tr, te = np.where(grp == g_tr)[0], np.where(grp == g_te)[0]
                for s in range(3):
                    r = score(X, ym, tr, te, has, s)
                    r.update(majority=float(np.bincount(ym[te]).max() / len(te)),
                             option_share_test=float(has[te].mean()), n_test=int(len(te)), n_train=int(len(tr)))
                    res[f"{task}|capture{d}|{s}"] = r
                print(task, "capture", d, {k: round(v, 3) for k, v in r.items() if isinstance(v, float)}, flush=True)
        res[f"{task}|meta"] = meta
        json.dump(res, open(a.out, "w"), indent=1)
    json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
