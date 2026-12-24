"""
Experiment 5, version 2 (Phase 7 of the revision): does a deletion-style faithfulness verdict depend
on the removal operator?

For one cell (synthetic data and strength, or a real-packet task; one seed) and each model:
  1. every explainer gives a global field ranking (mean |attribution| over the ground-truth packets);
     two references are added: RANDOM (mean of 5 random orders) and ORACLE (fields ordered by their
     PacketDO output-level necessity, measured on a disjoint half of the packets);
  2. for each removal operator (packetdo, zero_mask, zero_fix, mean_fix, and cond_knn on synthetic
     data or cond_group by flow on real data), the top-j fields are removed cumulatively, j = 1..K,
     and the deletion curve records the mean |change in predicted-class probability| (output AOPC)
     and the accuracy drop (accuracy AOPC, the version-1 score);
  3. an insertion curve under PacketDO: start with all K candidate fields resampled, restore the
     top-j, and record how much of the original output is recovered.
Rankings of the explainers under each operator are compared with Kendall's tau, with a bootstrap
over packets for its interval.

Usage:
  python e1_operator_validity/run_e5_v2.py synth --data "" --p 1.0 --seed 0
  python e1_operator_validity/run_e5_v2.py real --task iscx2 --seed 0 --mask ip      (needs the prep cache)
Writes e1_operator_validity/results/e5v2_<cell>_seed<seed>.json
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, itertools, json, os, pickle, sys, time
import numpy as np
import torch
from scipy.stats import kendalltau

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import models as M, groundtruth as GT, explainers as EX, explainers_v2 as EX2
from benchmark.generate import pkt_to_bytes
from benchmark.run_audit import split, P_TAGS
from packetdo.operators_v2 import OperatorSet

RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
N_RANDOM = 5


def curves(proba, packets, y, order, opset, operator, K, **kw):
    """Deletion curve for one ranking: (output change, accuracy) after removing the top-j fields."""
    P0 = proba(packets)
    c = P0.argmax(1)
    idx = np.arange(len(packets))
    acc0 = float((c == y).mean())
    dout, dacc = [], []
    for j in range(1, K + 1):
        P1 = proba(opset.apply(packets, order[:j], operator, **kw))
        dout.append(float(np.abs(P0[idx, c] - P1[idx, c]).mean()))
        dacc.append(acc0 - float((P1.argmax(1) == y).mean()))
    return dout, dacc


def insertion(proba, packets, order, opset, K, all_fields, **kw):
    """Insertion curve under PacketDO: all candidates resampled, then the top-j restored."""
    P0 = proba(packets)
    c = P0.argmax(1)
    idx = np.arange(len(packets))
    full = float(np.abs(P0[idx, c] - proba(opset.apply(packets, all_fields, "packetdo", **kw))[idx, c]).mean())
    rec = []
    for j in range(1, K + 1):
        rest = [f for f in all_fields if f not in order[:j]]
        P1 = proba(opset.apply(packets, rest, "packetdo", **kw))
        rec.append(float(1 - np.abs(P0[idx, c] - P1[idx, c]).mean() / max(full, 1e-9)))
    return rec


def evaluate_cell(proba, packets, y, fields, attributions, opset, operators, K, seed, **kw):
    rng = np.random.default_rng(seed)
    n = len(packets)
    half = rng.permutation(n)
    a_idx, b_idx = half[: n // 2], half[n // 2:]
    # oracle order from PacketDO necessity on half A; all curves on half B
    pa = [packets[i] for i in a_idx]
    kw_a = {k: (np.asarray(v)[a_idx] if k == "group_of" else v) for k, v in kw.items()}
    P0 = proba(pa); c = P0.argmax(1); ii = np.arange(len(pa))
    nout = {f: float(np.abs(P0[ii, c] - proba(opset.apply(pa, [f], "packetdo", **kw_a))[ii, c]).mean()) for f in fields}
    pb = [packets[i] for i in b_idx]; yb = y[b_idx]
    orders = {k: [fields[i] for i in np.argsort(-np.asarray(v).mean(0) if np.ndim(v) == 2 else -np.asarray(v))]
              for k, v in attributions.items()}
    orders["ORACLE"] = sorted(fields, key=lambda f: -nout[f])
    out = {"K": K, "oracle_nout_halfA": nout, "orders": orders, "deletion": {}, "insertion": {}}
    kw_b = {k: (np.asarray(v)[b_idx] if k == "group_of" else v) for k, v in kw.items()}
    for op_name in operators:
        out["deletion"][op_name] = {}
        for name, order in orders.items():
            d_out, d_acc = curves(proba, pb, yb, order, opset, op_name, K, **kw_b)
            out["deletion"][op_name][name] = {"out": d_out, "acc": d_acc,
                                              "aopc_out": float(np.mean(d_out)), "aopc_acc": float(np.mean(d_acc))}
        rnd = [curves(proba, pb, yb, list(rng.permutation(fields)), opset, op_name, K, **kw_b) for _ in range(N_RANDOM)]
        out["deletion"][op_name]["RANDOM"] = {"out": list(np.mean([r[0] for r in rnd], 0)),
                                              "acc": list(np.mean([r[1] for r in rnd], 0)),
                                              "aopc_out": float(np.mean([np.mean(r[0]) for r in rnd])),
                                              "aopc_acc": float(np.mean([np.mean(r[1]) for r in rnd]))}
    for name, order in orders.items():
        ins = insertion(proba, pb, order, opset, K, fields, **kw_b)
        out["insertion"][name] = {"curve": ins, "auc": float(np.mean(ins))}
    # explainer ranking under each operator, and agreement between operators
    expl = [k for k in attributions]
    out["ranking"] = {op: sorted(expl, key=lambda e: -out["deletion"][op][e]["aopc_out"]) for op in operators}
    taus = {}
    for o1, o2 in itertools.combinations(operators, 2):
        s1 = [out["deletion"][o1][e]["aopc_out"] for e in expl]
        s2 = [out["deletion"][o2][e]["aopc_out"] for e in expl]
        taus[f"{o1}|{o2}"] = float(kendalltau(s1, s2).statistic) if len(expl) > 2 else float("nan")
    out["kendall_tau_out"] = taus
    taus_acc = {}
    for o1, o2 in itertools.combinations(operators, 2):
        s1 = [out["deletion"][o1][e]["aopc_acc"] for e in expl]
        s2 = [out["deletion"][o2][e]["aopc_acc"] for e in expl]
        taus_acc[f"{o1}|{o2}"] = float(kendalltau(s1, s2).statistic) if len(expl) > 2 else float("nan")
    out["kendall_tau_acc"] = taus_acc
    return out


def synth(data, p, seed, K):
    from benchmark.run_audit_v2 import load_tagged
    X, y, pkts = load_tagged(data, p)
    tr, te = split(len(X), seed)
    te = te[:int(os.environ.get("E5_N", 800))]
    Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
    pkte = [pkts[i] for i in te]
    fields = list(GT.CANDIDATE_FIELDS)
    steps = 40 if not data else 400
    cnn = M.train_cnn(Xtr, ytr, epochs=steps, seed=seed)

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
    attr_cnn = {"Saliency": EX2._fields_per_sample(EX2.cnn_saliency_local(cnn, Xte), fields),
                "IntegratedGradients": EX2._fields_per_sample(EX2.cnn_ig_local(cnn, Xte), fields),
                "Occlusion (v1)": np.array([EX.bytes_to_fields(EX.cnn_occlusion(cnn, Xte, yte))[f] for f in fields])}
    try:
        attr_cnn["DeepSHAP"] = EX2._fields_per_sample(EX2.cnn_deepshap_local(cnn, Xte, Xtr), fields)
    except Exception:
        pass
    imp = EX.rf_scores_to_fields(EX.rf_impurity(rf))
    attr_rf = {"Impurity": np.array([imp.get(f, 0.0) for f in fields]),
               "TreeSHAP path-dependent": EX2.rf_features_to_fields(EX2.rf_treeshap_local(rf, Fte), fields),
               "TreeSHAP interventional": EX2.rf_features_to_fields(
                   EX2.rf_treeshap_local(rf, Fte, mode="interventional", bg=Ftr), fields)}
    return {"cell": f"synthetic {data or 'paper'} p={p}", "seed": seed,
            "cnn": evaluate_cell(proba_cnn, pkte, yte, fields, attr_cnn, opset, ops, K, seed, drop_cols=drop_cols),
            "rf": evaluate_cell(proba_rf, pkte, yte, fields, attr_rf, opset, ops, K, seed, drop_cols=drop_cols)}


def real(task, seed, mask, K):
    from realdata_v2 import pcapio, fieldmap as FM, models_mc as MM
    from realdata_v2.run_real_v2 import CACHE, _stratified_head, prep
    if not os.path.exists(os.path.join(CACHE, f"{task}.pkl")):
        prep(task)
    d = pickle.load(open(os.path.join(CACHE, f"{task}.pkl"), "rb"))
    raws, y, fids, names = d["raws"], d["y"], d["fids"], d["names"]
    C = len(names)
    tr, te, _ = pcapio.flow_split(y, fids, seed)
    gi = _stratified_head(y, te, int(os.environ.get("E5_N", 800)), seed)
    pk_all = pcapio.to_scapy(raws)
    pk_gt = [pk_all[i] for i in gi]
    win = 80
    maps = np.stack([FM.region_map(raws[i], win) for i in gi])
    fields = list(FM.INTERVENABLE)
    Xtr = FM.windows([raws[i] for i in tr], win, mask)
    Xgt = FM.windows([raws[i] for i in gi], win, mask)
    cnn = MM.train_cnn(Xtr, y[tr], C, seed=seed).cpu()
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
    attr_cnn = {"Saliency": FM.regions_to_fields(EX2.cnn_saliency_local(cnn, Xgt), maps, fields),
                "IntegratedGradients": FM.regions_to_fields(EX2.cnn_ig_local(cnn, Xgt), maps, fields)}
    import shap
    n = min(200, len(gi))
    c = rf.predict(Fgt[:n]).astype(int)

    def pick(sv):
        sv = np.asarray(sv)
        if sv.ndim == 3 and sv.shape[-1] == C:
            return sv[np.arange(n), :, c]
        if sv.ndim == 3:
            return sv[c, np.arange(n), :]
        return sv
    attr_rf = {"Impurity": FM.features_to_fields(np.atleast_2d(rf.feature_importances_), fields)[0],
               "TreeSHAP path-dependent": FM.features_to_fields(pick(shap.TreeExplainer(rf).shap_values(Fgt[:n], check_additivity=False)), fields),
               "TreeSHAP interventional": FM.features_to_fields(pick(shap.TreeExplainer(rf, data=Ftr[:100], feature_perturbation="interventional").shap_values(Fgt[:n], check_additivity=False)), fields)}
    grp = fids[gi]
    return {"cell": f"{task} mask={mask}", "seed": seed,
            "cnn": evaluate_cell(proba_cnn, pk_gt, y[gi], fields, attr_cnn, opset, ops, K, seed, group_of=grp, drop_cols=drop_cols),
            "rf": evaluate_cell(proba_rf, pk_gt, y[gi], fields, attr_rf, opset, ops, K, seed, group_of=grp, drop_cols=drop_cols)}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="kind", required=True)
    s = sub.add_parser("synth"); s.add_argument("--data", default=""); s.add_argument("--p", type=float, default=1.0)
    s.add_argument("--seed", type=int, default=0); s.add_argument("--K", type=int, default=5)
    r = sub.add_parser("real"); r.add_argument("--task", required=True); r.add_argument("--seed", type=int, default=0)
    r.add_argument("--mask", default="ip"); r.add_argument("--K", type=int, default=5)
    a = ap.parse_args()
    t0 = time.time()
    torch.manual_seed(a.seed)
    if a.kind == "synth":
        rec = synth(a.data, a.p, a.seed, a.K)
        tag = f"synth_{(a.data + '_') if a.data else ''}{P_TAGS[a.p]}"
    else:
        rec = real(a.task, a.seed, a.mask, a.K)
        tag = f"real_{a.task}_{a.mask}"
    rec["seconds"] = round(time.time() - t0, 1)
    out = os.path.join(RES, f"e5v2_{tag}_seed{a.seed}.json")
    json.dump(rec, open(out, "w"), indent=1)
    for fam in ("cnn", "rf"):
        e = rec[fam]
        print(f"[{fam}] ranking by output AOPC per operator: {e['ranking']}")
        print(f"   kendall tau (output): {e['kendall_tau_out']}")
        for op_name, d in e["deletion"].items():
            print(f"   {op_name:10s} " + " ".join(f"{k}={v['aopc_out']:.3f}" for k, v in d.items()))
    print("seconds", rec["seconds"], "->", out)


if __name__ == "__main__":
    main()
