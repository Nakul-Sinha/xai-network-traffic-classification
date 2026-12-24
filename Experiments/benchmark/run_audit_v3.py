"""
Synthetic benchmark, round 3.

Changes from run_audit_v2.py:
  - the byte CNN is trained to convergence (validation-loss early stopping, models.train_cnn_converge)
    instead of a fixed 40 full-batch steps;
  - `--mode sweep` audits one CNN trajectory after a list of fixed step counts, to show how false
    confidence depends on training length (necessity-only labels, no pair or sufficiency search);
  - the reference uses the per-field checksum-matched floor and the audit scores visible, varying
    fields with recall and chance level (groundtruth_v2.label_fields_matched, explainers_v2.audit_v3);
  - `--data winonly` is a control in which only tcp.window is planted and ip.ttl is noise.

Usage:
  python benchmark/run_audit_v3.py --p 1.0 --seed 0 --mode converge --extra
  python benchmark/run_audit_v3.py --p 0.7 --seed 0 --mode sweep --steps 40,100,200,400,1000
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, json, os, sys, time
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import models as M, groundtruth as GT, explainers as EX
from benchmark import groundtruth_v2 as GT2, explainers_v2 as EX2, explainers_extra_v2 as EXX
from benchmark.generate import pkt_to_bytes, build
from benchmark.run_audit import split, P_TAGS, NULL_FIELD
from benchmark.run_audit_v2 import load_tagged, _clean

RES = os.environ.get("OUT", os.path.join(HERE, "results_v3")); os.makedirs(RES, exist_ok=True)


def load_any(data, p):
    if data == "winonly":
        from scapy.all import IP
        pk, X, y = build(6000, p, 0, winonly=True)
        return X, y, [IP(bytes(q)) for q in pk]
    return load_tagged(data, p)


def fields_agg(byte_attr, fields, agg):
    """Round 5: (n, WIN) byte attributions -> (n, len(fields)) under one byte-to-field rule (fixed layout)."""
    b = np.asarray(byte_attr, dtype=np.float64)
    out = []
    for f in fields:
        x = b[:, [i for i in EX2.BYTE_FIELD_OFFSETS[f] if i < b.shape[1]]]
        out.append({"mean": np.abs(x).mean(1), "sum": np.abs(x).sum(1), "max": np.abs(x).max(1),
                    "l2": np.sqrt((x ** 2).sum(1)), "signed_sum": np.abs(x.sum(1))}[agg])
    return np.stack(out, axis=1)


AGGREGATIONS = ("mean", "sum", "max", "l2", "signed_sum")


def cnn_explain(cnn, Xte, Xtr, fields, seed, extra, byte_out=None):
    byte = {"Saliency": EX2.cnn_saliency_local(cnn, Xte), "IntegratedGradients": EX2.cnn_ig_local(cnn, Xte)}
    expl = {k: EX2._fields_per_sample(v, fields) for k, v in byte.items()}
    try:
        byte["DeepSHAP"] = EX2.cnn_deepshap_local(cnn, Xte, Xtr)
        expl["DeepSHAP"] = EX2._fields_per_sample(byte["DeepSHAP"], fields)
    except Exception as e:
        expl["_err_deepshap"] = str(e)[:120]
    xx = {"Grad x Input": EXX.cnn_grad_x_input(cnn, Xte), "SmoothGrad": EXX.cnn_smoothgrad(cnn, Xte, seed=seed),
          "IG, data baseline": EXX.cnn_ig_data_baseline(cnn, Xte, Xtr, seed=seed)}
    if extra:
        x2, errs = EXX.cnn_extras(cnn, Xte, Xtr, seed=seed)
        xx.update({k: v for k, v in x2.items() if k in ("KernelSHAP", "LIME")})
    expl.update({k: EX2._fields_per_sample(v, fields) for k, v in xx.items()})
    byte.update(xx)
    if byte_out is not None:
        byte_out.update(byte)
    return {k: v for k, v in expl.items() if not k.startswith("_")}


def run(p, seed, draws, data, gt_n, mode, steps, extra):
    t0 = time.time()
    X, y, pkts = load_any(data, p)
    tr, te = split(len(X), seed)
    te = te[:min(gt_n, len(te))]
    Xtr, ytr, Xte, yte = X[tr], y[tr], X[te], y[te]
    pkte = [pkts[i] for i in te]
    fields = list(GT.CANDIDATE_FIELDS)
    rec = {"p": p, "seed": seed, "draws": draws, "n_test": len(te), "data": data or "binary", "mode": mode}
    arr = {}

    def make_proba(cnn):
        def proba(packets):
            with torch.no_grad():
                x = torch.tensor(np.stack([pkt_to_bytes(pk) for pk in packets]), dtype=torch.float32, device=M.DEVICE)
                return torch.softmax(cnn(x), 1).cpu().numpy()
        return proba

    if mode == "sweep":
        torch.manual_seed(seed)
        cnn = M.ByteCNN(X.shape[1], n_classes=int(y.max()) + 1).to(M.DEVICE)
        opt = torch.optim.Adam(cnn.parameters(), lr=1e-3); lf = torch.nn.CrossEntropyLoss()
        Xt = torch.tensor(Xtr, dtype=torch.float32); yt = torch.tensor(ytr, dtype=torch.long)
        done, rec["sweep"] = 0, {}
        for st in steps:
            cnn.train()
            for _ in range(st - done):
                opt.zero_grad(); lf(cnn(Xt), yt).backward(); opt.step()
            done = st; cnn.eval()
            proba = make_proba(cnn)
            acc0, summ, local = GT2.output_necessity(pkte, yte, proba, GT.make_sampler(pkts, seed=seed + 1), fields, draws)
            labels, cut = GT2.label_fields_matched(summ, {}, [], fields)
            gt = {"acc": acc0, "fields": fields, "summary": summ, "labels": labels, "cutoffs": cut,
                  "candidates": cut["candidates"], "local_dp": local}
            legacy, _ = GT2.label_fields(summ, {}, [], NULL_FIELD)
            expl = cnn_explain(cnn, Xte, Xtr, fields, seed, extra=False)
            rec["sweep"][str(st)] = {
                "acc": acc0, "summary": summ, "labels": labels, "labels_legacy": legacy,
                "candidates": cut["candidates"],
                "audit": {k: EX2.audit_v3(v, gt) for k, v in expl.items()},
                "audit_legacy": {k: EX2.audit_v2(v, dict(gt, labels=legacy)) for k, v in expl.items()}}
            print(f"[sweep {st}] acc={acc0:.3f} used={[f for f, l in labels.items() if l != 'unused']} "
                  + " ".join(f"{k}={r['fc']:.2f}" for k, r in rec['sweep'][str(st)]['audit'].items()), flush=True)
        rec["seconds"] = round(time.time() - t0, 1)
        return rec, arr

    # ---------------- converged ByteCNN ----------------
    cnn, info = M.train_cnn_converge(Xtr, ytr, seed=seed)
    rec["cnn_train"] = info
    proba_cnn = make_proba(cnn)

    def eval_cnn(packets, yy):
        return float((proba_cnn(packets).argmax(1) == yy).mean())

    gt = GT2.ground_truth_v2(pkte, yte, proba_cnn, eval_cnn, GT.make_sampler(pkts, seed=seed + 1),
                             fields, NULL_FIELD, draws)
    byte = {}
    expl = cnn_explain(cnn, Xte, Xtr, fields, seed, extra, byte_out=byte)
    expl["Occlusion (global, v1)"] = np.array([EX.bytes_to_fields(EX.cnn_occlusion(cnn, Xte, yte))[f] for f in fields])
    rec["cnn"] = {"test_acc": float((proba_cnn(pkte).argmax(1) == yte).mean()), "gt": _clean(gt),
                  "audit": {k: EX2.audit_v3(v, gt) for k, v in expl.items()},
                  "audit_legacy": {k: EX2.audit_v2(v, dict(gt, labels=gt["labels_legacy"])) for k, v in expl.items()},
                  "audit_direct": {k: EX2.audit_v3(v, gt, labels=gt["labels_direct"]) for k, v in expl.items()}}
    if os.environ.get("BYTE_ATTR"):  # round 5: the field audit under every byte-to-field rule
        rec["cnn"]["audit_agg"] = {agg: {k: EX2.audit_v3(fields_agg(v, fields, agg), gt) for k, v in byte.items()}
                                   for agg in AGGREGATIONS}
        arr.update({f"cnn_byte::{k}": np.asarray(v, dtype=np.float32) for k, v in byte.items()})
    arr["cnn_local_dp"] = gt["local_dp"]
    arr.update({f"cnn_attr::{k}": v for k, v in expl.items()})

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
    rec["rf"] = {"test_acc": float((proba_rf(pkte).argmax(1) == yte).mean()), "gt": _clean(gt_r),
                 "audit": {k: EX2.audit_v3(v, gt_r) for k, v in expl_r.items()},
                 "audit_legacy": {k: EX2.audit_v2(v, dict(gt_r, labels=gt_r["labels_legacy"])) for k, v in expl_r.items()},
                 "audit_direct": {k: EX2.audit_v3(v, gt_r, labels=gt_r["labels_direct"]) for k, v in expl_r.items()}}
    arr["rf_local_dp"] = gt_r["local_dp"]
    arr.update({f"rf_attr::{k}": v for k, v in expl_r.items()})
    rec["seconds"] = round(time.time() - t0, 1)
    return rec, arr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--p", type=float, required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--draws", type=int, default=5)
    ap.add_argument("--data", default="", choices=["", "xor", "4class", "winonly"])
    ap.add_argument("--gt_n", type=int, default=800)
    ap.add_argument("--mode", default="converge", choices=["converge", "sweep"])
    ap.add_argument("--steps", default="40,100,200,400,1000")
    ap.add_argument("--extra", action="store_true", help="add KernelSHAP and LIME")
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    rec, arr = run(a.p, a.seed, a.draws, a.data, a.gt_n, a.mode, [int(s) for s in a.steps.split(",")], a.extra)
    tag = (a.data or "binary") + "_" + P_TAGS[a.p] + "_" + a.mode
    out = os.path.join(RES, f"{os.environ.get('RUN_TAG', 'audit_v3')}_{tag}_seed{a.seed}.json")
    json.dump(_clean(rec), open(out, "w"), indent=1)
    if arr:
        np.savez_compressed(out.replace(".json", ".npz"), **arr)
    for fam in ("cnn", "rf"):
        if fam not in rec:
            continue
        g = rec[fam]["gt"]
        print(f"[{fam}] acc={g['acc']:.4f} train={rec.get('cnn_train') if fam == 'cnn' else ''}")
        print("   labels:", {f: l[0] for f, l in g["labels"].items()})
        print("   excess:", {f: round(v['excess'], 4) for f, v in g["summary"].items()})
        for m, r in rec[fam]["audit"].items():
            print(f"   {m:26s} FC={r['fc']:.2f} chance={r['chance']:.2f} recall={r['recall']:.2f} "
                  f"AUROC={r['auroc']:.2f} named={r['n_named']}/{r['n_cand']}")
    print("seconds", rec["seconds"], "->", out)


if __name__ == "__main__":
    main()
