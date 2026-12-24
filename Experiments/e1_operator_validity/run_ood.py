"""
Phase 2: how realistic is each intervention operator, and does the choice change the audit?

For one synthetic cell (same data, split and models as run_audit_v2.py) and every operator in
packetdo/operators_v2.py, per candidate field:
  validity   share of intervened packets that pass every protocol-validity predicate (E1)
  ood_auc    cross-validated AUC of a discriminator trained to tell intervened packets from the
             originals on the 80-byte model window (0.5 = indistinguishable). Folds keep each
             original and its intervened copy together.
  Nout       output-level necessity of the field for the ByteCNN and the RandomForest under that
             operator (mean |change in predicted-class probability|, 3 draws for random operators)
Then, per operator, fields are labelled necessary / unused (pairs and sufficient sets are left to
the main runs) and every explainer is audited against each operator's labels, which shows how much
the audit's verdict depends on the operator.
Finally, a checksum test: corrupt only the TCP checksum, only the IP checksum, or both, and measure
how much the models' outputs move. A model that ignores checksums is unaffected by zero-masking's
broken checksums, so any zero_mask vs zero_fix gap comes from the zeroed value itself.

Usage: python e1_operator_validity/run_ood.py --p 1.0 --seed 0
Writes e1_operator_validity/results/ood_v2_<p>_seed<seed>.json
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, json, os, sys, time
import numpy as np
import torch
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import models as M, groundtruth as GT, explainers as EX
from benchmark import groundtruth_v2 as GT2, explainers_v2 as EX2
from benchmark.generate import pkt_to_bytes
from benchmark.run_audit import load, split, P_TAGS, NULL_FIELD
from packetdo import validity as vd
from packetdo.operators_v2 import OperatorSet, corrupt_checksums

RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
OPS = ["packetdo", "zero_mask", "zero_fix", "mean_fix", "cond_knn"]
RANDOM_OPS = {"packetdo", "cond_knn"}


def ood_auc(orig, inter, seed=0):
    Xo = np.stack([pkt_to_bytes(p) for p in orig])
    Xi = np.stack([pkt_to_bytes(p) for p in inter])
    if np.array_equal(Xo, Xi):
        return 0.5
    X = np.concatenate([Xo, Xi]); y = np.r_[np.zeros(len(Xo)), np.ones(len(Xi))]
    g = np.r_[np.arange(len(Xo)), np.arange(len(Xi))]
    s = np.zeros(len(X))
    for tr, te in GroupKFold(n_splits=5).split(X, y, g):
        clf = HistGradientBoostingClassifier(max_iter=150, random_state=seed).fit(X[tr], y[tr])
        s[te] = clf.predict_proba(X[te])[:, 1]
    return float(roc_auc_score(y, s))


def response(proba, P0, c, packets):
    P1 = proba(packets)
    idx = np.arange(len(packets))
    return float(np.abs(P0[idx, c] - P1[idx, c]).mean()), float((P1.argmax(1) != c).mean())


def run(p, seed):
    t0 = time.time()
    X, y, pkts = load(p)
    tr, te = split(len(X), seed)
    te = te[:min(int(os.environ.get("OOD_N", 800)), len(te))]
    Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
    pkte = [pkts[i] for i in te]
    fields = list(GT.CANDIDATE_FIELDS)

    cnn = M.train_cnn(Xtr, ytr, epochs=40, seed=seed)

    def proba_cnn(packets):
        with torch.no_grad():
            x = torch.tensor(np.stack([pkt_to_bytes(pk) for pk in packets]), dtype=torch.float32, device=M.DEVICE)
            return torch.softmax(cnn(x), 1).cpu().numpy()

    Ftr = np.stack([M.packet_to_features(pkts[i]) for i in tr])
    Fte = np.stack([M.packet_to_features(pk) for pk in pkte])
    rf = M.train_rf(Ftr, ytr, seed=seed)

    def proba_rf(packets):
        return rf.predict_proba(np.stack([M.packet_to_features(pk) for pk in packets]))

    models = {"cnn": proba_cnn, "rf": proba_rf}
    base = {m: f(pkte) for m, f in models.items()}
    cls = {m: P.argmax(1) for m, P in base.items()}

    # featurizer columns per field, for the conditional operator's distance
    drop_cols = {}
    for i, nm in enumerate(M.RF_FEATURES):
        drop_cols.setdefault(EX.RF_TO_FIELD.get(nm, nm), []).append(i)
    ops = OperatorSet(pkts, seed=seed + 1, featurize=M.packet_to_features)

    res = {"p": p, "seed": seed, "fields": fields, "ops": {}}
    for opname in OPS:
        draws = 3 if opname in RANDOM_OPS else 1
        per = {}
        for f in fields:
            inter = ops.apply(pkte, [f], opname, drop_cols=drop_cols)
            valid = float(np.mean([vd.check(bytes(q)).get("valid", False) for q in inter]))
            auc = ood_auc(pkte, inter, seed)
            row = {"validity": valid, "ood_auc": auc}
            for m, prob in models.items():
                outs = [response(prob, base[m], cls[m], inter)]
                for _ in range(draws - 1):
                    outs.append(response(prob, base[m], cls[m], ops.apply(pkte, [f], opname, drop_cols=drop_cols)))
                nout = [o[0] for o in outs]
                row[m] = {"Nout": float(np.mean(nout)),
                          "Nout_se": float(np.std(nout, ddof=1) / np.sqrt(draws)) if draws > 1 else 0.0,
                          "flip": float(np.mean([o[1] for o in outs]))}
            per[f] = row
        res["ops"][opname] = per
        print(f"[{opname}] {time.time()-t0:.0f}s  " +
              " ".join(f"{f}:v{per[f]['validity']:.2f}/auc{per[f]['ood_auc']:.2f}/cnn{per[f]['cnn']['Nout']:.3f}/rf{per[f]['rf']['Nout']:.3f}"
                       for f in fields), flush=True)

    # explainers, computed once, audited against each operator's labels
    expl = {"cnn": {"Saliency": EX2._fields_per_sample(EX2.cnn_saliency_local(cnn, Xte), fields),
                    "IntegratedGradients": EX2._fields_per_sample(EX2.cnn_ig_local(cnn, Xte), fields)},
            "rf": {"TreeSHAP path-dependent": EX2.rf_features_to_fields(EX2.rf_treeshap_local(rf, Fte), fields),
                   "TreeSHAP interventional": EX2.rf_features_to_fields(
                       EX2.rf_treeshap_local(rf, Fte, mode="interventional", bg=Ftr), fields)}}
    try:
        expl["cnn"]["DeepSHAP"] = EX2._fields_per_sample(EX2.cnn_deepshap_local(cnn, Xte, Xtr), fields)
    except Exception as e:
        res["deepshap_error"] = str(e)[:120]
    res["audit_by_operator"] = {}
    for opname in OPS:
        res["audit_by_operator"][opname] = {}
        for m in models:
            summ = {f: {"Nout": res["ops"][opname][f][m]["Nout"], "Nout_se": res["ops"][opname][f][m]["Nout_se"],
                        "Nacc": 0.0} for f in fields}
            labels, cut = GT2.label_fields(summ, {}, [], NULL_FIELD)
            gt = {"fields": fields, "summary": summ, "labels": labels, "local_dp": np.zeros((len(pkte), len(fields)))}
            aud = {}
            for k, A in expl[m].items():
                a = EX2.audit_v2(A.mean(0), gt)  # global audit; local needs per-operator per-packet responses
                aud[k] = {kk: a[kk] for kk in ("named", "fc_v2_unused", "mass_on_unused", "auroc_used_vs_unused", "rho_Nout")}
            res["audit_by_operator"][opname][m] = {"labels": labels, "audit": aud}

    # checksum test
    res["checksum"] = {}
    for which in (("tcp",), ("ip",), ("ip", "tcp")):
        bad = corrupt_checksums(pkte, which, seed)
        valid = float(np.mean([vd.check(bytes(q)).get("valid", False) for q in bad]))
        res["checksum"]["+".join(which)] = {"validity": valid,
                                           **{m: dict(zip(("Nout", "flip"), response(prob, base[m], cls[m], bad)))
                                              for m, prob in models.items()}}
    res["seconds"] = round(time.time() - t0, 1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--p", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    res = run(a.p, a.seed)
    out = os.path.join(RES, f"ood_v2_{P_TAGS[a.p]}_seed{a.seed}.json")
    json.dump(res, open(out, "w"), indent=1)
    print("checksum:", json.dumps(res["checksum"]))
    for opname, d in res["audit_by_operator"].items():
        for m, v in d.items():
            nec = [f for f, l in v["labels"].items() if l == "necessary"]
            print(f"[{opname}/{m}] necessary={nec} " +
                  " ".join(f"{k}:FC={a['fc_v2_unused']:.2f},AUROC={a['auroc_used_vs_unused']:.2f}" for k, a in v["audit"].items()))
    print("seconds", res["seconds"], "->", out)


if __name__ == "__main__":
    main()
