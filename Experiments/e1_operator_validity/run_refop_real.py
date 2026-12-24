"""
Does the real-packet verdict depend on the operator that builds the reference?

For one real task and seed (addresses masked) we retrain the CNN, random forest and XGBoost exactly as
realdata_v2/run_real_v2.py does, check that they are identical to the paper's run ($PRIOR, by their
saliency and TreeSHAP attributions), and take every explainer's attributions from that run. We then
rebuild the single-field part of the reference with six operators (PacketDO, same-flow donor,
kNN-conditional, mean, zero with repair, zero mask): Nout per field (5 draws for random operators, 1
for fixed ones), the null floor from the masked addresses, and the same necessity rule. Pairs and
sufficient sets are not recomputed, so fields are labelled necessary or not, and false confidence is
the strict version: the share of named fields that are not individually necessary.

  python e1_operator_validity/run_refop_real.py --task iscx2 --seed 0
Writes e1_operator_validity/results/refop_real_<task>_seed<seed>.json
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, json, os, pickle, sys, time
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import groundtruth_v2 as GT2, explainers_v2 as EX2
from packetdo.operators_v2 import OperatorSet
from realdata_v2 import pcapio, fieldmap as FM, models_mc as MM
from realdata_v2.run_real_v2 import CACHE, _stratified_head, _pick, _same, prep

RES = os.path.join(HERE, "results"); os.makedirs(RES, exist_ok=True)
OPS = {"packetdo": 5, "cond_group": 5, "cond_knn": 5, "mean_fix": 1, "zero_fix": 1, "zero_mask": 1}


def run(task, seed, win=80, mask="ip", gt_n=800):
    t0 = time.time()
    if not os.path.exists(os.path.join(CACHE, f"{task}.pkl")):
        prep(task)
    d = pickle.load(open(os.path.join(CACHE, f"{task}.pkl"), "rb"))
    raws, y, fids, names = d["raws"], d["y"], d["fids"], d["names"]
    C = len(names)
    tr, te, _ = pcapio.flow_split(y, fids, seed)
    gi = _stratified_head(y, te, gt_n, seed)
    pk_all = pcapio.to_scapy(raws)
    pk_gt = [pk_all[i] for i in gi]
    maps = np.stack([FM.region_map(raws[i], win) for i in gi])
    fields = list(FM.INTERVENABLE)
    prior_json = os.path.join(os.environ["PRIOR"], f"real_v2_{task}_{mask}_seed{seed}.json")
    z = np.load(prior_json.replace(".json", ".npz"))

    Xtr = FM.windows([raws[i] for i in tr], win, mask)
    Xgt = FM.windows([raws[i] for i in gi], win, mask)
    cnn = MM.train_cnn(Xtr, y[tr], C, seed=seed).cpu()
    MM.DEVICE = "cpu"; EX2.M.DEVICE = "cpu"
    same = {"cnn": _same(FM.regions_to_fields(EX2.cnn_saliency_local(cnn, Xgt), maps, fields),
                         z["cnn_attr::Saliency"])}
    probas = {"cnn": lambda P: MM.cnn_proba(cnn, FM.windows([bytes(p) for p in P], win, mask))}
    Ftr = FM.feature_matrix([raws[i] for i in tr], mask)
    Fgt = FM.feature_matrix([raws[i] for i in gi], mask)
    import shap
    for fam in ("rf", "xgb"):
        mdl = MM.train_rf(Ftr, y[tr], seed=seed) if fam == "rf" else MM.train_xgb(Ftr, y[tr], C, seed=seed)
        n = min(200, len(gi))
        c = mdl.predict(Fgt[:n]).astype(int)
        sv = shap.TreeExplainer(mdl, feature_perturbation="tree_path_dependent").shap_values(Fgt[:n], check_additivity=False)
        same[fam] = _same(FM.features_to_fields(_pick(sv, c, C), fields), z[f"{fam}_attr::TreeSHAP path-dependent"])
        probas[fam] = (lambda m: lambda P: m.predict_proba(FM.feature_matrix([bytes(p) for p in P], mask)))(mdl)
    print(f"[{task} s{seed}] models identical to the paper's run: {same}  {time.time()-t0:.0f}s", flush=True)

    feat = lambda p: FM.features(bytes(p), "none")
    drop_cols = {}
    for i, nm in enumerate(FM.FEATURES):
        drop_cols.setdefault(FM.FEATURE_TO_FIELD.get(nm, nm), []).append(i)
    opset = OperatorSet(pk_all, seed=seed + 1, featurize=feat, groups=list(fids))
    grp = fids[gi]
    P0 = {m: f(pk_gt) for m, f in probas.items()}
    c0 = {m: P.argmax(1) for m, P in P0.items()}
    idx = np.arange(len(gi))
    null = ["ip.src", "ip.dst"]
    rec = {"task": task, "seed": seed, "mask": mask, "n": int(len(gi)), "models_identical": same, "ops": {}}
    for op_name, draws in OPS.items():
        summ = {m: {} for m in probas}
        for fn in fields:
            dps = {m: [] for m in probas}
            for _ in range(draws):
                inter = opset.apply(pk_gt, [fn], op_name, group_of=grp, drop_cols=drop_cols)
                for m, f in probas.items():
                    dps[m].append(float(np.abs(P0[m][idx, c0[m]] - f(inter)[idx, c0[m]]).mean()))
            for m in probas:
                summ[m][fn] = {"Nout": float(np.mean(dps[m])),
                               "Nout_se": float(np.std(dps[m], ddof=1) / np.sqrt(draws)) if draws > 1 else 0.0}
        rec["ops"][op_name] = {}
        for m in probas:
            labels, cut = GT2.label_fields(summ[m], {}, [], null)
            gt = {"fields": fields, "summary": {f: dict(v, Nacc=0.0) for f, v in summ[m].items()},
                  "labels": labels, "local_dp": np.zeros((len(gi), len(fields)))}
            attrs = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith(f"{m}_attr::")}
            aud = {}
            for k, a in attrs.items():
                r = EX2.audit_v2(a, gt)
                aud[k] = {"fc_strict": r["fc_v2_unused"], "auroc": r["auroc_used_vs_unused"], "named": r["named"]}
            rec["ops"][op_name][m] = {"summary": summ[m], "labels": labels, "cutoffs": cut, "audit": aud}
        print(f"  {op_name:10s} " + " | ".join(
            f"{m}: nec={sum(l == 'necessary' for l in rec['ops'][op_name][m]['labels'].values())} " +
            " ".join(f"{k[:8]}={v['fc_strict']:.2f}" for k, v in rec['ops'][op_name][m]['audit'].items())
            for m in probas) + f"  {time.time()-t0:.0f}s", flush=True)
    rec["seconds"] = round(time.time() - t0, 1)
    out = os.path.join(RES, f"refop_real_{task}_seed{seed}.json")
    json.dump(rec, open(out, "w"), indent=1)
    print("->", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--gt_n", type=int, default=800)
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    run(a.task, a.seed, gt_n=a.gt_n)
