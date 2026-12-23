"""
YaTC audit (second pre-trained traffic model, next to ET-BERT).

YaTC classifies a flow from its first five packets (MFR matrix). We fine-tune the released
pre-trained encoder with the authors' recipe (AdamW, layer-wise lr decay 0.75, base lr 2e-3 at batch
64, label smoothing 0.1, drop path 0.1, warm-up then cosine decay), build the version-2 ground truth
with flow-level PacketDO (yatc_v2/flows.py), and audit Saliency, Integrated Gradients (zero-byte and
data baselines), Grad x Input and the packet-stage CLS attention.

  python yatc_v2/run_yatc_v2.py prep --task ustc2
  python yatc_v2/run_yatc_v2.py run  --task ustc2 --seed 0 --mask ip
Environment: DATA_ROOTS (pcaps), CACHE, OUT, YATC_WEIGHTS (pretrained-model.pth).
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, json, math, os, pickle, sys, time
import numpy as np
import torch
import torch.nn as nn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import groundtruth as GT, groundtruth_v2 as GT2, explainers_v2 as EX2
from realdata_v2 import fieldmap as FM, pcapio
from realdata_v2.run_real_v2 import TASKS, _index_roots, _stratified_head, _clean
from yatc_v2 import flows as FL
from yatc_v2.model import YaTC, load_pretrained, param_groups

OUT = os.environ.get("OUT", os.path.join(HERE, "results"))
CACHE = os.environ.get("CACHE", os.path.join(HERE, "cache"))
DEV = "cuda" if torch.cuda.is_available() else "cpu"
CAP_FLOWS = {"iscx2": 3000, "ustc2": 3000, "iscx_vpn_apps": 1000, "ustc_malware": 1000}


def prep(task):
    idx = _index_roots()
    names = list(TASKS[task]["classes"])
    spec = {}
    for c, nm in enumerate(names):
        paths = [idx.get(f) for f in TASKS[task]["classes"][nm]]
        if any(p is None for p in paths):
            raise FileNotFoundError(f"{task}/{nm} not under DATA_ROOTS")
        spec[c] = paths
    t0 = time.time()
    flows, y, stats = FL.load_flows(spec, "/", CAP_FLOWS.get(task, 1000), seed=0)
    kept = [names[c] for c in spec if not stats[c].get("dropped")]
    os.makedirs(CACHE, exist_ok=True)
    pickle.dump({"flows": flows, "y": y, "names": kept, "stats": {names[c]: s for c, s in stats.items()}},
                open(os.path.join(CACHE, f"yatc_{task}.pkl"), "wb"))
    print(f"[prep {task}] {len(flows)} flows, {len(kept)} classes, {time.time() - t0:.0f}s")
    for c, s in stats.items():
        print(f"   {names[c]:16s}", s)


def train(model, X, y, epochs, bs=64, blr=2e-3, seed=0, log=print):
    torch.manual_seed(seed)
    lr = blr * bs / 256
    groups = param_groups(model)
    opt = torch.optim.AdamW(groups, lr=lr)
    steps_per = math.ceil(len(X) / bs)
    total, warm = epochs * steps_per, max(1, min(20, epochs // 10)) * steps_per
    crit = nn.CrossEntropyLoss(label_smoothing=0.1)
    Xt, yt = torch.tensor(X), torch.tensor(y, dtype=torch.long)
    g = torch.Generator().manual_seed(seed)
    step = 0
    model.train()
    for ep in range(epochs):
        perm = torch.randperm(len(X), generator=g)
        corr = 0
        for i in range(0, len(X), bs):
            b = perm[i:i + bs]
            f = step / warm if step < warm else 0.5 * (1 + math.cos(math.pi * (step - warm) / max(1, total - warm)))
            for gr in opt.param_groups:
                gr["lr"] = max(lr * f, 1e-6) * gr["lr_scale"]
            out = model(Xt[b].to(DEV))
            loss = crit(out, yt[b].to(DEV))
            opt.zero_grad(); loss.backward(); opt.step()
            corr += int((out.argmax(1).cpu() == yt[b]).sum())
            step += 1
        if (ep + 1) % max(1, epochs // 10) == 0 or ep == epochs - 1:
            log(f"  epoch {ep + 1}/{epochs}: train_acc={corr / len(X):.4f}")
    model.eval()
    return model


@torch.no_grad()
def proba_x(model, X, bs=512):
    out = []
    for i in range(0, len(X), bs):
        out.append(torch.softmax(model(torch.tensor(X[i:i + bs]).to(DEV)), 1).cpu().numpy())
    return np.concatenate(out, 0)


def _grad(model, x, c):
    x = x.clone().detach().requires_grad_(True)
    out = model(x).gather(1, c[:, None]).sum()
    return torch.autograd.grad(out, x)[0]


def explain(model, X, Xbg, seed=0, bs=100, steps=32):
    """Byte attributions (n, 1600) for the predicted class, plus packet-stage attention mapped to bytes."""
    rng = np.random.default_rng(seed)
    res = {k: [] for k in ("Saliency", "IntegratedGradients", "IG, data baseline", "Grad x Input", "Attention")}
    for i in range(0, len(X), bs):
        x = torch.tensor(X[i:i + bs]).to(DEV)
        with torch.no_grad():
            c = model(x, keep_attention=True).argmax(1)
            att = model.packet_attn.mean(2).cpu().numpy()            # (b, 5, 80)
        base = torch.full_like(x, -1.0)                               # all-zero bytes
        g = _grad(model, x, c)
        res["Saliency"].append(g)
        res["Grad x Input"].append(g * (x - base))
        tot = torch.zeros_like(x)
        for a in np.linspace(0, 1, steps):
            tot += _grad(model, base + a * (x - base), c) / steps
        res["IntegratedGradients"].append(tot * (x - base))
        tot = torch.zeros_like(x)
        for _ in range(steps):
            b = torch.tensor(Xbg[rng.integers(0, len(Xbg), len(x))]).to(DEV)
            a = torch.tensor(rng.random((len(x), 1, 1, 1)), dtype=torch.float32).to(DEV)
            tot += (x - b) * _grad(model, b + a * (x - b), c) / steps
        res["IG, data baseline"].append(tot)
        A = np.zeros((len(x), 5, 8, 40), dtype=np.float32)            # patch (r, c) covers rows 2r..2r+1, cols 2c..2c+1
        a5 = att.reshape(len(x), 5, 4, 20)
        A[:] = np.repeat(np.repeat(a5, 2, axis=2), 2, axis=3)
        res["Attention"].append(A.reshape(len(x), 1600))
    out = {}
    for k, v in res.items():
        out[k] = np.concatenate([t.detach().cpu().numpy().reshape(len(t), -1) if torch.is_tensor(t) else t
                                 for t in v], 0)
    return out


def run(task, seed, mask, epochs, gt_n, draws, log=print):
    t0 = time.time()
    d = pickle.load(open(os.path.join(CACHE, f"yatc_{task}.pkl"), "rb"))
    flows, y, names = d["flows"], d["y"], d["names"]
    C = len(names)
    fids = np.arange(len(flows))
    tr, te, notes = pcapio.flow_split(y, fids, seed)
    gi = _stratified_head(y, te, gt_n, seed)
    log(f"=== YaTC v2 | task={task} mask={mask} seed={seed} classes={C} flows={len(flows)} "
        f"train={len(tr)} test={len(te)} gt={len(gi)} device={DEV} ===")
    Xall, maps_all = FL.batch(flows, mask)
    model = YaTC(C).to("cpu")
    missing, unexpected = load_pretrained(model, os.environ["YATC_WEIGHTS"])
    log(f"  pretrained: missing={missing} unexpected={len(unexpected)} keys")
    if any(k.startswith(("blocks.", "patch_embed.", "cls_token", "pos_embed")) for k in missing):
        raise RuntimeError(f"pre-trained encoder not loaded: missing {missing}")
    model = model.to(DEV)
    train(model, Xall[tr], y[tr], epochs, seed=seed, log=log)
    test_acc = float((proba_x(model, Xall[te]).argmax(1) == y[te]).mean())
    log(f"  test_acc={test_acc:.4f}  fine-tune {time.time() - t0:.0f}s")

    sflows = FL.to_scapy(flows)
    s_gt = [sflows[i] for i in gi]
    GT._apply = FL.flow_apply      # flow-level PacketDO everywhere the ground truth intervenes
    GT2._apply = FL.flow_apply
    GT2._apply_ctrl = FL.flow_apply_ctrl   # matched checksum-path control (round 3)
    sampler = FL.FlowSampler(sflows, seed=seed + 1)

    def proba(sf):
        return proba_x(model, FL.batch(FL.as_bytes(sf), mask)[0])

    def evaluate(sf, yy):
        return float((proba(sf).argmax(1) == yy).mean())

    fields = list(FM.INTERVENABLE)
    null = ["ip.src", "ip.dst"] if mask == "ip" else None
    gt = GT2.ground_truth_v2(s_gt, y[gi], proba, evaluate, sampler, fields, null, draws, invisible=null or [])
    log(f"  ground truth {time.time() - t0:.0f}s; labels={ {f: l[0] for f, l in gt['labels'].items()} }")
    Xgt, maps_gt = Xall[gi], maps_all[gi]
    B = explain(model, Xgt, Xall[tr], seed=seed)
    expl = {k: FM.regions_to_fields(v, maps_gt, fields) for k, v in B.items()}
    audit = {k: EX2.audit_v3(v, gt) for k, v in expl.items()}
    audit_legacy = {k: EX2.audit_v2(v, dict(gt, labels=gt["labels_legacy"])) for k, v in expl.items()}
    side = {}
    for k in ("Saliency", "IntegratedGradients", "Attention"):
        A = np.abs(B[k]); tot = A.sum()
        side[k] = {r: float(A[maps_gt == FM.RID[r]].sum() / tot) for r in FM.DEPENDENT + FM.OTHER + ["ip.src", "ip.dst"]}
    rec = {"task": task, "classes": names, "seed": seed, "mask": mask, "epochs": epochs, "draws": draws,
           "n_flows": len(flows), "n_train": int(len(tr)), "n_test": int(len(te)), "n_gt": int(len(gi)),
           "split": notes, "data": _clean(d["stats"]), "pretrained_missing": missing,
           "yatc": {"test_acc": test_acc, "gt": _clean(gt), "audit": audit, "audit_legacy": audit_legacy,
                    "byte_mass": side,
                    # round 5: the field audit under every byte-to-field rule
                    "audit_agg": {agg: {k: EX2.audit_v3(FM.regions_to_fields(v, maps_gt, fields, agg), gt)
                                        for k, v in B.items()} for agg in FM.AGGREGATIONS}},
           "device": DEV, "seconds": round(time.time() - t0, 1)}
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, f"{os.environ.get('RUN_TAG', 'yatc_v3')}_{task}_{mask}_seed{seed}.json")
    json.dump(rec, open(out, "w"), indent=1)
    np.savez_compressed(out.replace(".json", ".npz"), gt_index=gi, local_dp=gt["local_dp"],
                        maps_gt=np.asarray(maps_gt, dtype=np.int16),
                        **{f"attr::{k}": v for k, v in expl.items()},
                        **{f"byte::{k}": np.asarray(v, dtype=np.float32) for k, v in B.items()})
    g = gt
    log(f"  acc(gt)={g['acc']:.4f} R={g['R']} sets={g['R_sets']}")
    log("  Nout: " + str({f: round(v['Nout'], 4) for f, v in g["summary"].items()}))
    for m, r in audit.items():
        log(f"  {m:20s} FC={r['fc']:.2f} chance={r['chance']:.2f} recall={r['recall']:.2f} "
            f"AUROC={r['auroc']:.2f} named={r['n_named']} legacyFC={audit_legacy[m]['fc_v2_unused']:.2f}")
    log(f"seconds {rec['seconds']} -> {out}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep"); p.add_argument("--task", required=True, choices=list(TASKS))
    r = sub.add_parser("run")
    r.add_argument("--task", required=True, choices=list(TASKS))
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--mask", default="ip", choices=list(FM.MASKS))
    r.add_argument("--epochs", type=int, default=200)
    r.add_argument("--gt_n", type=int, default=400)
    r.add_argument("--draws", type=int, default=5)
    a = ap.parse_args()
    if a.cmd == "prep":
        prep(a.task)
    else:
        torch.manual_seed(a.seed); np.random.seed(a.seed)
        run(a.task, a.seed, a.mask, a.epochs, a.gt_n, a.draws, log=lambda s: print(s, flush=True))


if __name__ == "__main__":
    main()
