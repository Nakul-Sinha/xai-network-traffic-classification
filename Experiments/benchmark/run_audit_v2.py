"""
Benchmark driver, version 2: same data, split, models and seeds as run_audit.py, scored with the
version-2 ground truth (output-level necessity, repeated draws, necessary/redundant/unused labels)
and the version-2 audit (predicted-class attributions, local and threshold-free metrics).

Usage:
  python benchmark/run_audit_v2.py --p 1.0 --seed 0
Writes results_v2/audit_v2_<p>_seed<seed>.json
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, json, os, sys, time
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import models as M, groundtruth as GT, explainers as EX
from benchmark import groundtruth_v2 as GT2, explainers_v2 as EX2, explainers_extra_v2 as EXX
from benchmark.generate import pkt_to_bytes
from benchmark.run_audit import load, split, P_TAGS, NULL_FIELD

RES = os.path.join(HERE, "results_v2"); os.makedirs(RES, exist_ok=True)
ARR = {}  # per-packet arrays saved next to the JSON so labels can be re-derived without rerunning


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items() if k != "local_dp"}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


def load_tagged(data, p):
    """data '' = the paper's benchmark (generate.py); 'xor' or '4class' = generate_v2.py variants."""
    if not data:
        return load(p)
    import pickle
    from scapy.all import IP
    tag = f"{data}_{P_TAGS[p]}"
    d = np.load(os.path.join(HERE, "data", f"{tag}.npz"))
    raws = pickle.load(open(os.path.join(HERE, "data", f"{tag}_pkts.pkl"), "rb"))
    return d["X"], d["y"], [IP(r) for r in raws]


def run(p, seed, draws, data="", gt_n=800, epochs=40, extra=False):
    t0 = time.time()
    X, y, pkts = load_tagged(data, p)
    tr, te = split(len(X), seed)
    te = te[:min(gt_n, len(te))] if gt_n > 0 else te
    Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
    pkte = [pkts[i] for i in te]
    fields = list(GT.CANDIDATE_FIELDS)
    rec = {"p": p, "seed": seed, "draws": draws, "n_test": len(te), "data": data or "paper", "cnn_steps": epochs}

    # ---------------- ByteCNN ----------------
    cnn = M.train_cnn(Xtr, ytr, epochs=epochs, seed=seed)

    def proba_cnn(packets):
        with torch.no_grad():
            x = torch.tensor(np.stack([pkt_to_bytes(pk) for pk in packets]), dtype=torch.float32, device=M.DEVICE)
            return torch.softmax(cnn(x), 1).cpu().numpy()

    def eval_cnn(packets, yy):
        return float((proba_cnn(packets).argmax(1) == yy).mean())

    gt = GT2.ground_truth_v2(pkte, yte, proba_cnn, eval_cnn, GT.make_sampler(pkts, seed=seed + 1),
                             fields, NULL_FIELD, draws)
    expl = {
        "Saliency": EX2._fields_per_sample(EX2.cnn_saliency_local(cnn, Xte), fields),
        "IntegratedGradients": EX2._fields_per_sample(EX2.cnn_ig_local(cnn, Xte), fields),
        "Occlusion (global, v1)": np.array([EX.bytes_to_fields(EX.cnn_occlusion(cnn, Xte, yte))[f] for f in fields]),
    }
    try:
        expl["DeepSHAP"] = EX2._fields_per_sample(EX2.cnn_deepshap_local(cnn, Xte, Xtr), fields)
    except Exception as e:  # keep the run alive; record why
        rec["deepshap_error"] = str(e)[:120]
    if extra:
        xx, errs = EXX.cnn_extras(cnn, Xte, Xtr, seed=seed)
        expl.update({k: EX2._fields_per_sample(v, fields) for k, v in xx.items()})
        if errs:
            rec["cnn_extra_errors"] = errs
    rec["cnn"] = {"gt": _clean(gt), "audit": {k: EX2.audit_v2(v, gt) for k, v in expl.items()}}
    ARR["cnn_local_dp"] = gt["local_dp"]
    ARR.update({f"cnn_attr::{k}": v for k, v in expl.items()})

    # ---------------- RandomForest ----------------
    Ftr = np.stack([M.packet_to_features(pkts[i]) for i in tr])
    Fte = np.stack([M.packet_to_features(pk) for pk in pkte])
    rf = M.train_rf(Ftr, ytr, seed=seed)

    def proba_rf(packets):
        return rf.predict_proba(np.stack([M.packet_to_features(pk) for pk in packets]))

    def eval_rf(packets, yy):
        return float((proba_rf(packets).argmax(1) == yy).mean())

    gt_r = GT2.ground_truth_v2(pkte, yte, proba_rf, eval_rf, GT.make_sampler(pkts, seed=seed + 1),
                               fields, NULL_FIELD, draws)
    imp = EX.rf_scores_to_fields(EX.rf_impurity(rf))
    expl_r = {
        "Impurity (global)": np.array([imp.get(f, 0.0) for f in fields]),
        "TreeSHAP path-dependent": EX2.rf_features_to_fields(EX2.rf_treeshap_local(rf, Fte), fields),
        "TreeSHAP interventional": EX2.rf_features_to_fields(
            EX2.rf_treeshap_local(rf, Fte, mode="interventional", bg=Ftr), fields),
    }
    if extra:
        xx, errs = EXX.tree_extras(rf, Fte, Ftr, seed=seed)
        expl_r.update({k: EX2.rf_features_to_fields(v, fields) for k, v in xx.items()})
        if errs:
            rec["rf_extra_errors"] = errs
    rec["rf"] = {"gt": _clean(gt_r), "audit": {k: EX2.audit_v2(v, gt_r) for k, v in expl_r.items()}}
    ARR["rf_local_dp"] = gt_r["local_dp"]
    ARR.update({f"rf_attr::{k}": v for k, v in expl_r.items()})
    rec["seconds"] = round(time.time() - t0, 1)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--p", type=float, required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--draws", type=int, default=5)
    ap.add_argument("--data", default="", choices=["", "xor", "4class"])
    ap.add_argument("--gt_n", type=int, default=800, help="ground-truth packets; 0 = the full test set")
    ap.add_argument("--epochs", type=int, default=40, help="full-batch CNN training steps (paper: 40; xor/4class need 400)")
    ap.add_argument("--extra", action="store_true",
                    help="add Grad x Input, SmoothGrad, IG with data baseline, KernelSHAP and LIME")
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    rec = run(a.p, a.seed, a.draws, a.data, a.gt_n, a.epochs, a.extra)
    tag = (a.data + "_" if a.data else "") + P_TAGS[a.p] + ("_full" if a.gt_n == 0 else "") + ("_x" if a.extra else "")
    out = os.path.join(RES, f"audit_v2_{tag}_seed{a.seed}.json")
    json.dump(rec, open(out, "w"), indent=1)
    np.savez_compressed(out.replace(".json", ".npz"), **ARR)
    for fam in ("cnn", "rf"):
        g = rec[fam]["gt"]
        print(f"[{fam}] acc={g['acc']:.4f} R={g['R']} sets={g['R_sets']}")
        print("   labels:", {f: l[0] for f, l in g["labels"].items()})
        print("   Nout:", {f: round(v['Nout'], 4) for f, v in g["summary"].items()})
        for m, r in rec[fam]["audit"].items():
            print(f"   {m:28s} FCv1={r['fc_v1_acc']:.2f} FCv2={r['fc_v2_unused']:.2f} "
                  f"notNec={r['fc_v2_not_necessary']:.2f} AUROC={r['auroc_used_vs_unused']:.2f} "
                  f"massUnused={r['mass_on_unused']:.2f} localRho={r.get('local_rho_mean', float('nan')):.2f}")
    print("seconds", rec["seconds"], "->", out)


if __name__ == "__main__":
    main()
