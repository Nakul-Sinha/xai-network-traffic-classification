"""
Experiment 5, round 3: deletion curves with common random draws, against round-3 labels.

Changes from version 2 (less sampling noise in the deletion comparison):
  * common random numbers: removing field F uses the same draws for every explainer's curve. Fields are
    removed one at a time, cumulatively, and the operator's random state is reseeded from (repeat, field)
    before each removal, so the packets after removing a set S are the same whatever order S came in;
  * every curve is averaged over R repeats (default 3) with different draws;
  * every explainer of the main audit is included (CNN: nine; tree models: five);
  * the synthetic CNN is trained to convergence (models.train_cnn_converge); real data use the round-3
    flow-capped sample and split;
  * false confidence for the same models is computed on half A of the packets with the round-3 single-field
    rule (matched checksum control, candidates only), so deletion scores and FC refer to the same models.

Usage:
  python e1_operator_validity/run_e5_v3.py synth --p 1.0 --seed 0
  python e1_operator_validity/run_e5_v3.py real --task iscx2 --seed 0          (needs the v3 prep cache)
Writes $OUT or e1_operator_validity/results_v3/e5v3_<cell>_seed<seed>.json
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, itertools, json, os, pickle, sys, time, zlib
import numpy as np
import torch
from scipy.stats import kendalltau

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import models as M, groundtruth as GT, groundtruth_v2 as GT2, explainers as EX, explainers_v2 as EX2
from benchmark import explainers_extra_v2 as EXX
from benchmark.generate import pkt_to_bytes
from benchmark.run_audit import split, P_TAGS
from packetdo.operators_v2 import OperatorSet

RES = os.environ.get("OUT", os.path.join(HERE, "results_v3")); os.makedirs(RES, exist_ok=True)
N_RANDOM = 5


def _reseed(opset, rep, field):
    s = (zlib.crc32(f"{rep}|{field}".encode()) & 0x7FFFFFFF)
    opset.rng = np.random.default_rng(s)
    opset.pooled.rng = np.random.default_rng(s + 1)


def removed(packets, order, opset, operator, rep, cache, **kw):
    """Packets after removing order[:j] for j = 1..len(order), with common random draws."""
    out, cur, key = [], packets, ()
    for f in order:
        key = key + (f,)
        k = (operator, rep, frozenset(key))
        if k not in cache:
            _reseed(opset, rep, f)
            cache[k] = opset.apply(cur, [f], operator, **kw)
        cur = cache[k]
        out.append(cur)
    return out


def curve(proba, packets, P0, c, order, opset, operator, R, cache, proba_cache, **kw):
    idx = np.arange(len(packets))
    reps = []
    for r in range(R):
        steps = removed(packets, order, opset, operator, r, cache, **kw)
        vals = []
        for j, pk in enumerate(steps):
            k = (operator, r, frozenset(order[:j + 1]))
            if k not in proba_cache:
                proba_cache[k] = proba(pk)
            vals.append(float(np.abs(P0[idx, c] - proba_cache[k][idx, c]).mean()))
        reps.append(vals)
    reps = np.array(reps)
    return reps.mean(0).tolist(), reps.std(0, ddof=1).tolist() if R > 1 else [0.0] * len(order)


def evaluate_cell(proba, packets, y, fields, attributions, opset, operators, K, seed, R, invisible=(), **kw):
    rng = np.random.default_rng(seed)
    n = len(packets)
    half = rng.permutation(n)
    a_idx, b_idx = half[: n // 2], half[n // 2:]
    pa = [packets[i] for i in a_idx]
    kw_a = {k: (np.asarray(v)[a_idx] if k == "group_of" else v) for k, v in kw.items()}
    # round-3 single-field reference on half A (matched checksum control)
    acc0, summ, _ = GT2.output_necessity(pa, y[a_idx], proba, GT.make_sampler(packets, seed=seed + 1), fields, 5)
    visible = [f for f in fields if f not in set(invisible)]
    labels, cut = GT2.label_fields_matched(summ, {}, [], visible)
    gt = {"fields": fields, "summary": summ, "labels": labels, "candidates": cut["candidates"]}
    audit = {k: EX2.audit_v3(v, gt) for k, v in attributions.items()}
    cand = cut["candidates"]
    pb = [packets[i] for i in b_idx]
    kw_b = {k: (np.asarray(v)[b_idx] if k == "group_of" else v) for k, v in kw.items()}
    P0 = proba(pb); c = P0.argmax(1)
    glob = {k: (np.abs(np.asarray(v)).mean(0) if np.ndim(v) == 2 else np.abs(np.asarray(v))) for k, v in attributions.items()}
    orders = {k: [cand[i] for i in np.argsort(-np.array([g[fields.index(f)] for f in cand]))][:K] for k, g in glob.items()}
    orders["ORACLE"] = sorted(cand, key=lambda f: -summ[f]["excess"])[:K]
    rnd_orders = [list(rng.permutation(cand))[:K] for _ in range(N_RANDOM)]
    out = {"K": K, "R": R, "labels_halfA": labels, "candidates": cand, "audit_halfA": audit, "orders": orders,
           "deletion": {}}
    for op_name in operators:
        cache, pcache = {}, {}
        d = {}
        for name, order in orders.items():
            m, s = curve(proba, pb, P0, c, order, opset, op_name, R, cache, pcache, **kw_b)
            d[name] = {"out": m, "sd_over_draws": s, "aopc_out": float(np.mean(m))}
        rc = [curve(proba, pb, P0, c, o, opset, op_name, R, cache, pcache, **kw_b)[0] for o in rnd_orders]
        d["RANDOM"] = {"out": list(np.mean(rc, 0)), "aopc_out": float(np.mean(rc))}
        lo, hi = d["RANDOM"]["aopc_out"], d["ORACLE"]["aopc_out"]
        for name in orders:
            d[name]["share_of_oracle"] = float((d[name]["aopc_out"] - lo) / (hi - lo)) if hi > lo else float("nan")
        out["deletion"][op_name] = d
    expl = list(attributions)
    out["ranking"] = {op: sorted(expl, key=lambda e: -out["deletion"][op][e]["aopc_out"]) for op in operators}
    out["kendall_tau_out"] = {f"{o1}|{o2}": float(kendalltau([out["deletion"][o1][e]["aopc_out"] for e in expl],
                                                            [out["deletion"][o2][e]["aopc_out"] for e in expl]).statistic)
                              for o1, o2 in itertools.combinations(operators, 2)}
    return out


def synth(data, p, seed, K, R):
    from benchmark.run_audit_v3 import load_any, cnn_explain
    X, y, pkts = load_any(data, p)
    tr, te = split(len(X), seed)
    te = te[:int(os.environ.get("E5_N", 800))]
    Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
    pkte = [pkts[i] for i in te]
    fields = list(GT.CANDIDATE_FIELDS)
    cnn, info = M.train_cnn_converge(Xtr, ytr, seed=seed)

    def proba_cnn(packets):
        with torch.no_grad():
            x = torch.tensor(np.stack([pkt_to_bytes(pk) for pk in packets]), dtype=torch.float32, device=M.DEVICE)
            return torch.softmax(cnn(x), 1).cpu().numpy()

    Ftr = np.stack([M.packet_to_features(pkts[i]) for i in tr])
    Fte = np.stack([M.packet_to_features(pk) for pk in pkte])
    rf = M.train_rf(Ftr, ytr, seed=seed)

    def proba_rf(packets):
        return rf.predict_proba(np.stack([M.packet_to_features(pk) for pk in packets]))

    drop_cols = {}
    for i, nm in enumerate(M.RF_FEATURES):
        drop_cols.setdefault(EX.RF_TO_FIELD.get(nm, nm), []).append(i)
    opset = OperatorSet(pkts, seed=seed + 1, featurize=M.packet_to_features)
    ops = ["packetdo", "zero_mask", "zero_fix", "mean_fix", "cond_knn"]
    byte = {}
    attr_cnn = cnn_explain(cnn, Xte, Xtr, fields, seed, extra=True, byte_out=byte)
    if os.environ.get("E5_AGG"):  # round 5: same naming as the real-data path below
        from benchmark.run_audit_v3 import fields_agg
        attr_cnn = {}
        for j, agg in enumerate(os.environ["E5_AGG"].split(",")):
            for k, v in byte.items():
                attr_cnn[k if j == 0 else f"{k} [{agg}]"] = fields_agg(v, fields, agg)
    imp = EX.rf_scores_to_fields(EX.rf_impurity(rf))
    attr_rf = {"Impurity (global)": np.array([imp.get(f, 0.0) for f in fields]),
               "TreeSHAP path-dependent": EX2.rf_features_to_fields(EX2.rf_treeshap_local(rf, Fte), fields),
               "TreeSHAP interventional": EX2.rf_features_to_fields(
                   EX2.rf_treeshap_local(rf, Fte, mode="interventional", bg=Ftr), fields)}
    xx, _ = EXX.tree_extras(rf, Fte, Ftr, seed=seed)
    attr_rf.update({k: EX2.rf_features_to_fields(v, fields) for k, v in xx.items()})
    return {"cell": f"synthetic {data or 'binary'} p={p}", "seed": seed, "cnn_train": info,
            "cnn": evaluate_cell(proba_cnn, pkte, yte, fields, attr_cnn, opset, ops, K, seed, R, drop_cols=drop_cols),
            "rf": evaluate_cell(proba_rf, pkte, yte, fields, attr_rf, opset, ops, K, seed, R, drop_cols=drop_cols)}


def real(task, seed, mask, K, R):
    from realdata_v2 import pcapio, fieldmap as FM, models_mc as MM
    from realdata_v2.run_real_v2 import CACHE, _stratified_head, prep
    path = os.path.join(CACHE, f"{task}_v3.pkl")
    if not os.path.exists(path):
        prep(task)
    d = pickle.load(open(path, "rb"))
    raws, y, fids, names = d["raws"], d["y"], d["fids"], d["names"]
    C = len(names)
    tr, te, _ = pcapio.flow_split_v3(y, fids, seed)
    gi = _stratified_head(y, te, int(os.environ.get("E5_N", 800)), seed)
    pk_all = pcapio.to_scapy(raws)
    pk_gt = [pk_all[i] for i in gi]
    win = 80
    maps = np.stack([FM.region_map(raws[i], win) for i in gi])
    fields = list(FM.INTERVENABLE)
    Xtr = FM.windows([raws[i] for i in tr], win, mask)
    Xgt = FM.windows([raws[i] for i in gi], win, mask)
    if os.environ.get("CNN_FIXED_EPOCHS"):
        cnn = MM.train_cnn(Xtr, y[tr], C, seed=seed).cpu()
    else:  # round 4: validation early stopping on held-out training flows, as in run_real_v2
        cnn, _info = MM.train_cnn_es(Xtr, y[tr], fids[tr], C, seed=seed); cnn = cnn.cpu()
        print(f"[cnn] early stop: best epoch {_info['best_epoch']} of {_info['epochs_run']}", flush=True)
    MM.DEVICE = "cpu"; EX2.M.DEVICE = "cpu"

    def proba_cnn(packets):
        return MM.cnn_proba(cnn, FM.windows([bytes(p) for p in packets], win, mask))

    Ftr = FM.feature_matrix([raws[i] for i in tr], mask)
    Fgt = FM.feature_matrix([raws[i] for i in gi], mask)
    rf = MM.train_rf(Ftr, y[tr], seed=seed)

    def proba_rf(packets):
        return rf.predict_proba(FM.feature_matrix([bytes(p) for p in packets], mask))

    feat = lambda p: FM.features(bytes(p), "none")
    drop_cols = {}
    for i, nm in enumerate(FM.FEATURES):
        drop_cols.setdefault(FM.FEATURE_TO_FIELD.get(nm, nm), []).append(i)
    opset = OperatorSet(pk_all, seed=seed + 1, featurize=feat, groups=list(fids))
    ops = ["packetdo", "zero_mask", "zero_fix", "mean_fix", "cond_group"]
    import shap
    byte = {"Saliency": EX2.cnn_saliency_local(cnn, Xgt), "IntegratedGradients": EX2.cnn_ig_local(cnn, Xgt)}
    n = min(200, len(gi))
    with torch.no_grad():
        c_gt = MM.cnn_proba(cnn, Xgt).argmax(1)
    e = shap.DeepExplainer(cnn, torch.tensor(Xtr[:100], dtype=torch.float32))
    sv = np.asarray(e.shap_values(torch.tensor(Xgt[:n], dtype=torch.float32), check_additivity=False))
    sv = sv[np.arange(n), :, c_gt[:n]] if sv.ndim == 3 and sv.shape[-1] == C else (sv[c_gt[:n], np.arange(n), :] if sv.ndim == 3 else sv)
    byte["DeepSHAP"] = sv
    xx, _ = EXX.cnn_extras(cnn, Xgt, Xtr, seed=seed)
    byte.update(xx)
    # round 5: the byte-to-field rule decides the field ranking of byte explainers; the first rule in
    # E5_AGG keeps the plain explainer name, the others are added as "<explainer> [<rule>]"
    aggs = os.environ.get("E5_AGG", "mean").split(",")
    attr_cnn = {}
    for j, agg in enumerate(aggs):
        for k, v in byte.items():
            attr_cnn[k if j == 0 else f"{k} [{agg}]"] = FM.regions_to_fields(v, maps[:len(v)], fields, agg)
    c = rf.predict(Fgt[:n]).astype(int)

    def pick(sv):
        sv = np.asarray(sv)
        if sv.ndim == 3 and sv.shape[-1] == C:
            return sv[np.arange(n), :, c]
        if sv.ndim == 3:
            return sv[c, np.arange(n), :]
        return sv
    attr_rf = {"Impurity (global)": FM.features_to_fields(np.atleast_2d(rf.feature_importances_), fields)[0],
               "TreeSHAP path-dependent": FM.features_to_fields(pick(shap.TreeExplainer(rf).shap_values(Fgt[:n], check_additivity=False)), fields),
               "TreeSHAP interventional": FM.features_to_fields(pick(shap.TreeExplainer(rf, data=Ftr[:100], feature_perturbation="interventional").shap_values(Fgt[:n], check_additivity=False)), fields)}
    xt, _ = EXX.tree_extras(rf, Fgt, Ftr, seed=seed)
    attr_rf.update({k: FM.features_to_fields(v, fields) for k, v in xt.items()})
    grp = fids[gi]
    inv = FM.MASKS[mask]
    return {"cell": f"{task} mask={mask}", "seed": seed,
            "cnn": evaluate_cell(proba_cnn, pk_gt, y[gi], fields, attr_cnn, opset, ops, K, seed, R, invisible=inv,
                                 group_of=grp, drop_cols=drop_cols),
            "rf": evaluate_cell(proba_rf, pk_gt, y[gi], fields, attr_rf, opset, ops, K, seed, R, invisible=inv,
                                group_of=grp, drop_cols=drop_cols)}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="kind", required=True)
    s = sub.add_parser("synth"); s.add_argument("--data", default=""); s.add_argument("--p", type=float, default=1.0)
    s.add_argument("--seed", type=int, default=0); s.add_argument("--K", type=int, default=5); s.add_argument("--R", type=int, default=3)
    r = sub.add_parser("real"); r.add_argument("--task", required=True); r.add_argument("--seed", type=int, default=0)
    r.add_argument("--mask", default="ip"); r.add_argument("--K", type=int, default=5); r.add_argument("--R", type=int, default=3)
    a = ap.parse_args()
    t0 = time.time()
    torch.manual_seed(a.seed)
    if a.kind == "synth":
        rec = synth(a.data, a.p, a.seed, a.K, a.R)
        tag = f"synth_{(a.data + '_') if a.data else ''}{P_TAGS[a.p]}"
    else:
        rec = real(a.task, a.seed, a.mask, a.K, a.R)
        tag = f"real_{a.task}_{a.mask}"
    rec["seconds"] = round(time.time() - t0, 1)
    out = os.path.join(RES, f"{os.environ.get('RUN_TAG', 'e5v4')}_{tag}_seed{a.seed}.json")
    json.dump(rec, open(out, "w"), indent=1)
    for fam in ("cnn", "rf"):
        e = rec[fam]
        print(f"[{fam}] ranking by output AOPC: {e['ranking']['packetdo']}")
        d = e["deletion"]["packetdo"]
        for k in e["audit_halfA"]:
            print(f"   {k:24s} FC={e['audit_halfA'][k]['fc']:.2f} rec={e['audit_halfA'][k]['recall']:.2f} "
                  f"AOPC={d[k]['aopc_out']:.3f} share_of_oracle={d[k]['share_of_oracle']:.2f}")
    print("seconds", rec["seconds"], "->", out)


if __name__ == "__main__":
    main()
