"""
Operator validity and detectability on REAL packets (companion to run_ood.py, which uses synthetic data).

For one real task prepared by realdata_v2/run_real_v2.py (cached packets, flow ids) and every operator in
packetdo/operators_v2.py, per intervenable field:
  validity   share of intervened packets that pass every protocol-validity predicate
  ood_auc    cross-validated AUC of a discriminator trained to tell intervened packets from the
             originals on the model's 80-byte window, IP addresses masked as in the main runs
             (0.5 = indistinguishable). Folds keep each original and its intervened copy together.
Packets come from the flow-grouped test split, so the operators' pools (all packets) and the
evaluated packets match the main runs. cond_group resamples from packets of the same flow.

Usage: CACHE=... python e1_operator_validity/run_ood_real.py --task iscx2 --seed 0 [--n 800]
Writes $OUT/ood_real_<task>_seed<seed>.json
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, json, os, pickle, sys, time
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from packetdo import validity as vd
from packetdo.operators_v2 import OperatorSet
from realdata_v2 import fieldmap as FM, pcapio

CACHE = os.environ.get("CACHE", os.path.join(os.path.dirname(HERE), "realdata_v2", "cache"))
OUT = os.environ.get("OUT", os.path.join(HERE, "results"))
OPS = ["packetdo", "zero_mask", "zero_fix", "mean_fix", "cond_knn", "cond_group"]


def ood_auc(Xo, Xi, seed=0):
    if np.array_equal(Xo, Xi):
        return 0.5
    X = np.concatenate([Xo, Xi]); y = np.r_[np.zeros(len(Xo)), np.ones(len(Xi))]
    g = np.r_[np.arange(len(Xo)), np.arange(len(Xi))]
    s = np.zeros(len(X))
    for tr, te in GroupKFold(n_splits=5).split(X, y, g):
        clf = HistGradientBoostingClassifier(max_iter=150, random_state=seed).fit(X[tr], y[tr])
        s[te] = clf.predict_proba(X[te])[:, 1]
    return float(roc_auc_score(y, s))


def stratified_head(y, idx, n, seed):
    rng = np.random.default_rng(seed)
    idx = np.array(idx)
    classes = np.unique(y[idx])
    per = max(1, n // len(classes))
    out = []
    for c in classes:
        pool = idx[y[idx] == c]
        out += list(rng.choice(pool, size=min(per, len(pool)), replace=False))
    return np.array(sorted(out))


def run(task, seed, n, mask, win):
    t0 = time.time()
    d = pickle.load(open(os.path.join(CACHE, f"{task}.pkl"), "rb"))
    raws, y, fids = d["raws"], d["y"], d["fids"]
    tr, te, _ = pcapio.flow_split(y, fids, seed)
    gi = stratified_head(y, te, n, seed)
    pk_all = pcapio.to_scapy(raws)
    pk = [pk_all[i] for i in gi]
    groups_all = [int(f) if not isinstance(f, str) else f for f in fids]
    group_of = [groups_all[i] for i in gi]
    feat = lambda p: FM.features(bytes(p), mask)
    drop_cols = {}
    for j, nm in enumerate(FM.FEATURES):
        drop_cols.setdefault(FM.FEATURE_TO_FIELD.get(nm, nm), []).append(j)
    ops = OperatorSet(pk_all, seed=seed + 1, featurize=feat, groups=groups_all)
    base_valid = float(np.mean([vd.check(bytes(q)).get("valid", False) for q in pk]))
    Xo = FM.windows([bytes(q) for q in pk], win, mask)
    res = {"task": task, "seed": seed, "n": int(len(pk)), "mask": mask, "win": win,
           "baseline_validity": base_valid, "fields": list(FM.INTERVENABLE), "ops": {}}
    for opname in OPS:
        per = {}
        for f in FM.INTERVENABLE:
            inter = ops.apply(pk, [f], opname, group_of=group_of, drop_cols=drop_cols)
            valid = float(np.mean([vd.check(bytes(q)).get("valid", False) for q in inter]))
            changed = float(np.mean([bytes(a) != bytes(b) for a, b in zip(pk, inter)]))
            Xi = FM.windows([bytes(q) for q in inter], win, mask)
            per[f] = {"validity": valid, "changed": changed, "ood_auc": ood_auc(Xo, Xi, seed)}
        res["ops"][opname] = per
        print(f"[{task} s{seed} {opname}] {time.time()-t0:.0f}s " +
              " ".join(f"{f}:v{per[f]['validity']:.2f}/a{per[f]['ood_auc']:.2f}" for f in FM.INTERVENABLE),
              flush=True)
    res["seconds"] = round(time.time() - t0, 1)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, f"ood_real_{task}_seed{seed}.json")
    json.dump(res, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n", type=int, default=800)
    ap.add_argument("--mask", default="ip")
    ap.add_argument("--win", type=int, default=80)
    a = ap.parse_args()
    run(a.task, a.seed, a.n, a.mask, a.win)
