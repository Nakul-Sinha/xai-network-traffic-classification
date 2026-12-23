"""
Pretrained ET-BERT audit, version 2 (Phase 5 of the revision plan).

Same data, flow split, candidate fields and version-2 ground truth as realdata_v2/run_real_v2.py,
with the real pretrained ET-BERT (linwhitehat/ET-BERT, WWW 2022) fine-tuned per task.

Input variants (--variant):
  native         ET-BERT's own regime: the IP header and the TCP ports are removed before
                 tokenizing (its get_feature_packet), and up to 128 bigram tokens follow
  header_masked  the full IP+TCP header is tokenized with the IP addresses zeroed, as for the
                 ByteCNN in run_real_v2.py

Every subword token covers two packet bytes; token scores (attention from [CLS] in the last layer,
gradient norm on the input embeddings, integrated gradients from a zero embedding) are spread over
the bytes each token covers, then summed into fields with the per-packet byte-to-field map.
Fields stripped from the native input are invisible to the model and serve as built-in null controls.

Usage:
  ETBERT_DIR=/path/with/repo_and_weights CACHE=... OUT=... \
  python etbert_v2/run_etbert_v2.py --task iscx2 --variant native --seed 0
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, json, os, pickle, sys, time
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import etbert_common as EC
from benchmark import groundtruth as GT, groundtruth_v2 as GT2, explainers_v2 as EX2
from realdata_v2 import pcapio, fieldmap as FM
from realdata_v2.run_real_v2 import _stratified_head, _clean, CACHE

OUT = os.environ.get("OUT", os.path.join(HERE, "results"))
DEVICE = EC.DEVICE
VARIANTS = {"native": {"win": 152, "strip_bytes": 24, "mask": "none"},
            "header_masked": {"win": 80, "strip_bytes": 0, "mask": "ip"}}


def set_seed(s):
    import random
    random.seed(s); np.random.seed(s); torch.manual_seed(s)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(s)


class Model:
    def __init__(self, n_classes, variant):
        v = VARIANTS[variant]
        self.win, self.mask = v["win"], v["mask"]
        self.tok = EC.ETBertTokenizer(EC.load_vocab(), seq_length=128, window_bytes=v["win"],
                                      strip_header_hexchars=2 * v["strip_bytes"])
        self.model, self.load_info = EC.load_etbert_classifier(n_classes)

    def _prep(self, raws):
        if self.mask == "none":
            return [r[:self.win] for r in raws]
        out = []
        for r in raws:
            b = bytearray(r[:self.win])
            lab = FM.region_map(r, len(b))
            for reg in FM.MASKS[self.mask]:
                for i in np.where(lab == FM.RID[reg])[0]:
                    b[i] = 0
            out.append(bytes(b))
        return out

    def batch(self, raws):
        return self.tok.encode_batch(self._prep(raws))

    def fit(self, raws, y, epochs=3, bs=32, lr=2e-5, seed=0, log=print):
        ids, seg, mask, _ = self.batch(raws)
        y = torch.tensor(np.asarray(y), dtype=torch.long)
        opt = torch.optim.AdamW(self.model.parameters(), lr=lr, weight_decay=1e-2)
        scaler = torch.cuda.amp.GradScaler(enabled=(DEVICE == "cuda"))
        g = torch.Generator().manual_seed(seed)
        self.model.train()
        for ep in range(epochs):
            perm = torch.randperm(len(ids), generator=g)
            tot = corr = 0
            for i in range(0, len(ids), bs):
                b = perm[i:i + bs]
                ib, sb, mb, yb = ids[b].to(DEVICE), seg[b].to(DEVICE), mask[b].to(DEVICE), y[b].to(DEVICE)
                opt.zero_grad()
                with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=(DEVICE == "cuda")):
                    out = self.model(input_ids=ib, attention_mask=mb, token_type_ids=sb, labels=yb)
                scaler.scale(out.loss).backward(); scaler.step(opt); scaler.update()
                corr += int((out.logits.argmax(-1) == yb).sum()); tot += len(b)
            log(f"  epoch {ep + 1}/{epochs}: train_acc={corr / tot:.4f}")
        self.model.eval()

    @torch.no_grad()
    def proba(self, raws, bs=256):
        ids, seg, mask, _ = self.batch(raws)
        out = []
        for i in range(0, len(ids), bs):
            with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=(DEVICE == "cuda")):
                lo = self.model(input_ids=ids[i:i + bs].to(DEVICE), attention_mask=mask[i:i + bs].to(DEVICE),
                                token_type_ids=seg[i:i + bs].to(DEVICE)).logits
            out.append(torch.softmax(lo.float(), -1).cpu().numpy())
        return np.concatenate(out)

    def token_scores(self, raws, kind, bs=32, ig_steps=20):
        """(n, win) per-byte scores for the predicted class: attention, saliency or ig."""
        ids, seg, mask, t2b = self.batch(raws)
        wemb = self.model.bert.embeddings.word_embeddings
        per_byte = np.zeros((len(raws), self.win))
        for i in range(0, len(ids), bs):
            ib, sb, mb = ids[i:i + bs].to(DEVICE), seg[i:i + bs].to(DEVICE), mask[i:i + bs].to(DEVICE)
            with torch.no_grad():
                out = self.model(input_ids=ib, attention_mask=mb, token_type_ids=sb, output_attentions=(kind == "attention"))
                pred = out.logits.argmax(-1)
            if kind == "attention":
                imp = out.attentions[-1].mean(1)[:, 0, :].float().cpu().numpy()
            else:
                base = wemb(ib).detach()
                if kind == "saliency":
                    e = base.clone().requires_grad_(True)
                    lo = self.model(inputs_embeds=e, attention_mask=mb, token_type_ids=sb).logits
                    imp = torch.autograd.grad(lo.gather(1, pred[:, None]).sum(), e)[0].norm(dim=-1)
                else:
                    tot = torch.zeros_like(base)
                    for a in np.linspace(1.0 / ig_steps, 1.0, ig_steps):
                        e = (a * base).clone().requires_grad_(True)
                        lo = self.model(inputs_embeds=e, attention_mask=mb, token_type_ids=sb).logits
                        tot += torch.autograd.grad(lo.gather(1, pred[:, None]).sum(), e)[0] / ig_steps
                    imp = (base * tot).sum(-1).abs()
                imp = imp.detach().float().cpu().numpy()
            for r in range(len(ib)):
                for p_, bytes_ in enumerate(t2b[i + r]):
                    for byte in bytes_:
                        if byte < self.win:
                            per_byte[i + r, byte] += imp[r, p_] / max(1, len(bytes_))
        return per_byte


def run(task, variant, seed, draws, gt_n, epochs, log=print):
    t0 = time.time()
    set_seed(seed)
    d = pickle.load(open(os.path.join(CACHE, f"{task}_v3.pkl"), "rb"))  # round-3 flow-capped sample
    raws, y, fids, names = d["raws"], d["y"], d["fids"], d["names"]
    C = len(names)
    tr, te, split_notes = pcapio.flow_split_v3(y, fids, seed)
    gi = _stratified_head(y, te, gt_n, seed)
    pk_all = pcapio.to_scapy(raws)
    pk_gt = [pk_all[i] for i in gi]
    m = Model(C, variant)
    win = m.win
    maps_gt = np.stack([FM.region_map(raws[i], win) for i in gi])
    fields = list(FM.INTERVENABLE)
    v = VARIANTS[variant]
    # null control: a field the model cannot see (stripped in native, zeroed in header_masked)
    null = ["ip.tos", "ip.id", "ip.flags", "ip.ttl", "ip.src", "ip.dst", "tcp.sport", "tcp.dport"] \
        if variant == "native" else ["ip.src", "ip.dst"]
    log(f"=== ET-BERT v3 | task={task} variant={variant} seed={seed} classes={C} device={DEVICE} ===")
    log(f"  pretrained tensors: {m.load_info}")
    m.fit([raws[i] for i in tr], y[tr], epochs=epochs, seed=seed, log=log)
    test_acc = float((m.proba([raws[i] for i in te]).argmax(1) == y[te]).mean())
    log(f"  test_acc={test_acc:.4f}  fine-tune+eval {time.time() - t0:.0f}s")

    def proba(packets):
        return m.proba([bytes(p) for p in packets])

    def evaluate(packets, yy):
        return float((proba(packets).argmax(1) == yy).mean())

    # round 3: matched checksum-path floor per field; fields hidden from the input are not scored
    gt = GT2.ground_truth_v2(pk_gt, y[gi], proba, evaluate, GT.make_sampler(pk_all, seed=seed + 1),
                             fields, null, draws, invisible=null)
    log(f"  ground truth done {time.time() - t0:.0f}s; labels={gt['labels']}")
    raw_gt = [raws[i] for i in gi]
    n_ex = min(400, len(gi))
    expl, byte = {}, {}
    for nm, kind in (("Attention", "attention"), ("Saliency", "saliency"), ("IntegratedGradients", "ig")):
        B = m.token_scores(raw_gt[:n_ex], kind)
        byte[nm] = B
        expl[nm] = FM.regions_to_fields(B, maps_gt[:n_ex], fields)
    side = {}
    for nm, kind in (("Attention", "attention"), ("Saliency", "saliency")):
        A = np.abs(m.token_scores(raw_gt[:200], kind)); tot = A.sum()
        side[nm] = {r: float(A[maps_gt[:200] == FM.RID[r]].sum() / tot) for r in FM.DEPENDENT + FM.OTHER}
    rec = {"task": task, "classes": names, "variant": variant, "variant_cfg": v, "seed": seed, "draws": draws,
           "epochs": epochs, "n_train": int(len(tr)), "n_test": int(len(te)), "n_gt": int(len(gi)),
           "split": split_notes, "load_info": m.load_info, "test_acc": test_acc, "null_field": null,
           "etbert": {"gt": _clean(gt), "audit": {k: EX2.audit_v3(a, gt) for k, a in expl.items()},
                      "audit_legacy": {k: EX2.audit_v2(a, dict(gt, labels=gt["labels_legacy"])) for k, a in expl.items()},
                      "byte_mass": side,
                      # round 5: the field audit under every byte-to-field rule (token scores are
                      # non-negative, so "signed_sum" equals "sum" here)
                      "audit_agg": {agg: {k: EX2.audit_v3(FM.regions_to_fields(b, maps_gt[:n_ex], fields, agg), gt)
                                          for k, b in byte.items()} for agg in FM.AGGREGATIONS}},
           "seconds": round(time.time() - t0, 1)}
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, f"{os.environ.get('RUN_TAG', 'etbert_v3')}_{task}_{variant}_seed{seed}.json")
    json.dump(rec, open(out, "w"), indent=1)
    np.savez_compressed(out.replace(".json", ".npz"), gt_index=gi, maps_gt=maps_gt, local_dp=gt["local_dp"],
                        **{f"attr::{k}": a for k, a in expl.items()},
                        **{f"byte::{k}": np.asarray(b, dtype=np.float32) for k, b in byte.items()})
    for k, r in rec["etbert"]["audit"].items():
        log(f"  {k:20s} FC={r['fc']:.2f} chance={r['chance']:.2f} recall={r['recall']:.2f} AUROC={r['auroc']:.2f} "
            f"named={r['n_named']}/{r['n_cand']} legacyFC={rec['etbert']['audit_legacy'][k]['fc_v2_unused']:.2f}")
    log(f"seconds {rec['seconds']} -> {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--variant", default="native", choices=list(VARIANTS))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--draws", type=int, default=5)
    ap.add_argument("--gt_n", type=int, default=800)
    ap.add_argument("--epochs", type=int, default=3)
    a = ap.parse_args()
    run(a.task, a.variant, a.seed, a.draws, a.gt_n, a.epochs)


if __name__ == "__main__":
    main()
