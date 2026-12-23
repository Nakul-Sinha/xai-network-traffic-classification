"""
CIC-IDS2017 flow-feature study, version 2 (Phase 6 of the revision plan).

Version 1 (realdata/a2_port_artifact.py) permuted one feature column at a time, scored the accuracy
drop, and explained the forest with path-dependent TreeSHAP only. Its Section 3.2 described flow
features as recomputed after an intervention, which the code did not do. This version is presented
honestly as a FEATURE-LEVEL reference, not as a protocol-valid intervention: flow features are
derived statistics (counts, byte totals, inter-arrival times) whose dependencies a column
permutation breaks. What it adds:
  - the version-2 ground truth on the model output: mean |change in predicted-class probability|
    over 5 permutation draws with standard errors, flip rate, accuracy drop;
  - a null-control feature (uniform noise appended before training) as the noise floor, so
    necessary / redundant / unused labels use the same rule as every other experiment;
  - pair necessity for the 15 most necessary features plus the Engelen flow-construction group;
  - TreeSHAP with both value functions (path-dependent and interventional), local and global,
    for a RandomForest (the paper's settings) and an XGBoost model;
  - several seeds (subsample, split and model seed change together).

Usage: python realdata_v2/run_flow_v2.py --seed 0     (CSV found under $DATA_ROOTS)
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, glob, itertools, json, os, sys, time, zlib
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import groundtruth_v2 as GT2, explainers_v2 as EX2

OUT = os.environ.get("OUT", os.path.join(HERE, "results"))
LABEL = "Attack Type"
NULL = "null_noise"
ENGELEN = ["Flow Duration", "Total Fwd Packets", "Total Length of Fwd Packets", "FIN Flag Count"]  # flow-construction group (Engelen et al. 2021)


def load_csv():
    hits = []
    for root in os.environ.get("DATA_ROOTS", ".").split(":"):
        hits += glob.glob(os.path.join(root, "**", "cicids2017_cleaned.csv"), recursive=True)
    df = pd.read_csv(hits[0])
    df.columns = [c.strip() for c in df.columns]
    df = df.replace([np.inf, -np.inf], np.nan).dropna()
    y = df.pop(LABEL).astype(str)
    return df, y


def stratified(idx_by_class, n, rng):
    """About n rows, proportional to class size, at least 50 per class (all rows if fewer)."""
    tot = sum(len(v) for v in idx_by_class.values())
    out = []
    for c, ids in idx_by_class.items():
        k = min(len(ids), max(50, int(round(n * len(ids) / tot))))
        out += list(rng.choice(ids, size=k, replace=False))
    return np.array(out)


def run(seed, n_sub, n_eval, n_shap, draws):
    t0 = time.time()
    rng = np.random.default_rng(seed)
    df, ys = load_csv()
    classes = sorted(ys.unique())
    y_all = ys.map({c: i for i, c in enumerate(classes)}).to_numpy()
    feats = list(df.columns) + [NULL]
    X_all = np.c_[df.to_numpy(dtype=np.float32), rng.random(len(df), dtype=np.float32)]
    by = {c: np.where(y_all == c)[0] for c in range(len(classes))}
    sub = stratified(by, n_sub, rng)
    rng.shuffle(sub)
    X, y = X_all[sub], y_all[sub]
    del X_all
    from sklearn.model_selection import train_test_split
    tr, te = train_test_split(np.arange(len(y)), test_size=0.3, stratify=y, random_state=seed)
    ev = stratified({c: te[y[te] == c] for c in range(len(classes))}, n_eval, rng)
    rec = {"seed": seed, "classes": classes, "features": feats, "n_sub": int(len(y)), "n_train": int(len(tr)),
           "n_test": int(len(te)), "n_eval": int(len(ev)), "draws": draws,
           "note": "feature-level column permutation; not a protocol-valid intervention"}
    arr = {"eval_index": sub[ev]}

    from sklearn.ensemble import RandomForestClassifier
    import xgboost as xgb
    import shap
    models = {
        "rf": RandomForestClassifier(n_estimators=100, max_depth=20, min_samples_leaf=20, n_jobs=-1, random_state=seed),
        "xgb": xgb.XGBClassifier(n_estimators=200, max_depth=8, learning_rate=0.1, tree_method="hist",
                                 objective="multi:softprob", n_jobs=-1, random_state=seed),
    }
    Xev, yev = X[ev], y[ev]
    for fam, mdl in models.items():
        mdl.fit(X[tr], y[tr])
        test_acc = float((mdl.predict(X[te]) == y[te]).mean())
        P0 = mdl.predict_proba(Xev)
        c0 = P0.argmax(1)
        idx = np.arange(len(ev))
        acc0 = float((c0 == yev).mean())

        def perm_resp(cols, r):
            Xp = Xev.copy()
            perm = r.permutation(len(Xp))
            Xp[:, cols] = Xp[perm][:, cols]  # one shared permutation: group do() keeps the group's joint
            P1 = mdl.predict_proba(Xp)
            return np.abs(P0[idx, c0] - P1[idx, c0]), P1.argmax(1)

        summ, local = {}, np.zeros((len(ev), len(feats)))
        for j, f in enumerate(feats):
            r = np.random.default_rng(seed * 1000 + j)
            dps, flips, accs = [], [], []
            for _ in range(draws):
                d, pred = perm_resp([j], r)
                local[:, j] += d / draws
                dps.append(d.mean()); flips.append(float((pred != c0).mean())); accs.append(acc0 - float((pred == yev).mean()))
            summ[f] = {"Nout": float(np.mean(dps)), "Nout_se": float(np.std(dps, ddof=1) / np.sqrt(draws)),
                       "flip": float(np.mean(flips)), "Nacc": float(np.mean(accs)),
                       "Nacc_se": float(np.std(accs, ddof=1) / np.sqrt(draws))}
        top = sorted([f for f in feats if f != NULL], key=lambda f: -summ[f]["Nout"])[:15]
        pairs = {}
        for f, g in itertools.combinations(top, 2):
            r = np.random.default_rng(zlib.crc32(f"{seed}|{f}|{g}".encode()))
            pairs[f"{f}|{g}"] = float(np.mean([perm_resp([feats.index(f), feats.index(g)], r)[0].mean() for _ in range(3)]))
        eng = [feats.index(f) for f in ENGELEN if f in feats]
        group = {"engelen": float(np.mean([perm_resp(eng, np.random.default_rng(seed + 7))[0].mean() for _ in range(3)]))} if eng else {}
        labels, cut = GT2.label_fields(summ, pairs, [], NULL)
        gt = {"acc": acc0, "fields": feats, "summary": summ, "pairs": pairs, "labels": labels, "cutoffs": cut,
              "local_dp": local, "group": group}
        n = min(n_shap, len(ev))
        c = c0[:n]

        def pick(sv):
            sv = np.asarray(sv)
            if sv.ndim == 3 and sv.shape[-1] == len(classes):
                return sv[np.arange(n), :, c]
            if sv.ndim == 3 and sv.shape[0] == len(classes):
                return sv[c, np.arange(n), :]
            return sv
        expl = {("Impurity (global)" if fam == "rf" else "Gain (global)"): np.asarray(mdl.feature_importances_, dtype=float)}
        expl["TreeSHAP path-dependent"] = np.abs(pick(shap.TreeExplainer(mdl, feature_perturbation="tree_path_dependent")
                                                      .shap_values(Xev[:n], check_additivity=False)))
        try:
            bg = X[tr][np.random.default_rng(seed).choice(len(tr), 100, replace=False)]
            expl["TreeSHAP interventional"] = np.abs(pick(shap.TreeExplainer(mdl, data=bg, feature_perturbation="interventional")
                                                          .shap_values(Xev[:n], check_additivity=False)))
        except Exception as ex:
            rec[f"{fam}_interventional_error"] = str(ex)[:200]
        audit = {k: EX2.audit_v2(v, gt) for k, v in expl.items()}
        dst = "Destination Port"
        rec[fam] = {"test_acc": test_acc, "gt": {k: v for k, v in gt.items() if k != "local_dp"}, "audit": audit,
                    "dst_port": {"Nout": summ.get(dst, {}).get("Nout"), "label": labels.get(dst),
                                 "rank_Nout": sorted(feats, key=lambda f: -summ[f]["Nout"]).index(dst) + 1 if dst in feats else None}}
        arr[f"{fam}_local_dp"] = local
        arr.update({f"{fam}_attr::{k}": v for k, v in expl.items()})
        print(f"[{fam}] test_acc={test_acc:.4f} necessary={[f for f, l in labels.items() if l == 'necessary']} "
              f"{time.time()-t0:.0f}s", flush=True)
        for k, a in audit.items():
            print(f"   {k:26s} FCv1={a['fc_v1_acc']:.2f} FCv2={a['fc_v2_unused']:.2f} AUROC={a['auroc_used_vs_unused']:.2f} "
                  f"massUnused={a['mass_on_unused']:.2f} localRho={a.get('local_rho_mean', float('nan')):.2f}", flush=True)
    rec["seconds"] = round(time.time() - t0, 1)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, f"flow_v2_cicids_seed{seed}.json")
    json.dump(rec, open(out, "w"), indent=1, default=float)
    np.savez_compressed(out.replace(".json", ".npz"), **arr)
    print("seconds", rec["seconds"], "->", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n_sub", type=int, default=300_000)
    ap.add_argument("--n_eval", type=int, default=5_000)
    ap.add_argument("--n_shap", type=int, default=300)
    ap.add_argument("--draws", type=int, default=5)
    a = ap.parse_args()
    run(a.seed, a.n_sub, a.n_eval, a.n_shap, a.draws)


if __name__ == "__main__":
    main()
