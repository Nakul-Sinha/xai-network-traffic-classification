"""Round-4 rescoring of the real-traffic runs.
- oracle explainer (importance = reference excess) scored like any explainer: its recall is the ceiling
  that the naming cut allows; recall is also reported relative to it; naming cuts 5/10/20%
- false confidence against chance per task, and the number of tasks below chance
- the three references (accuracy, single null floor, matched control) scored on the same candidate set
- results by data source (tasks that share captures are pooled)
Usage (from /home/user/v2/Experiments): python r4_analysis.py RESULTS_DIR/real PREFIX OUT_PREFIX"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.getcwd())
from benchmark import explainers_v2 as EX2

d, prefix, out = sys.argv[1], sys.argv[2], sys.argv[3]
SOURCE = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN",
          "ustc2": "USTC", "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT"}
TASKS = ["iscx2", "iscx_vpn_apps", "iscx_nonvpn_apps", "ustc2", "ustc_malware", "ustc_all", "vnat_apps"]
CUTS = (0.05, 0.10, 0.20)
R = defaultdict(lambda: defaultdict(list))   # (mask, fam, ex, metric) -> task -> values
REF = defaultdict(lambda: defaultdict(list))  # (mask, fam, ref, ex, metric) -> task -> values
TRAIN = defaultdict(list)
NEC = defaultdict(lambda: defaultdict(list))  # (op, fam) -> task -> necessary candidates per run
for f in sorted(glob.glob(os.path.join(d, f"{prefix}_*_seed*.json"))):
    r = json.load(open(f)); task, mask = r["task"], r["mask"]
    z = np.load(f[:-5] + ".npz")
    if "cnn_train" in r:
        TRAIN[(task, mask)].append({k: r["cnn_train"].get(k) for k in ("best_epoch", "epochs_run")} | {"acc": r["cnn"]["test_acc"]})
    if mask == "ip" and "refop" in r:
        for op, byfam in r["refop"].items():
            for fam, v in byfam.items():
                NEC[(op, fam)][task].append(sum(v["labels"][c] == "necessary" for c in v["candidates"]))
    for fam in ("cnn", "rf", "xgb"):
        if fam not in r:
            continue
        g = r[fam]["gt"]; fields = g["fields"]; cand = g["candidates"]
        attrs = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith(f"{fam}_attr::")}
        ex_all = np.array([max(g["summary"][x].get("excess", 0.0), 0.0) for x in fields])
        attrs["Oracle (reference excess)"] = ex_all
        gt = {"fields": fields, "labels": g["labels"], "candidates": cand, "summary": g["summary"]}
        orc = {c: EX2.audit_v3(ex_all, gt, named_frac=c)["recall"] for c in CUTS}
        for ex, A in attrs.items():
            for c in CUTS:
                a = EX2.audit_v3(A, gt, named_frac=c)
                for m in ("fc", "recall", "auroc", "chance", "n_named"):
                    R[(mask, fam, ex, f"{m}@{c:g}")][task].append(a.get(m, np.nan))
                R[(mask, fam, ex, f"relrec@{c:g}")][task].append(a["recall"] / orc[c] if orc[c] and orc[c] > 0 else np.nan)
            R[(mask, fam, ex, "rho")][task].append(EX2.audit_v3(A, gt)["rho_excess"])
            # per-run AUROC is coarse (few unused candidates) and tcp.flags is often the unused one;
            # recompute AUROC with tcp.flags removed from the candidates, and record the number of unused candidates
            gnf = dict(gt, candidates=[c for c in cand if c != "tcp.flags"])
            R[(mask, fam, ex, "auroc_noflags")][task].append(EX2.audit_v3(A, gnf)["auroc"])
            R[(mask, fam, ex, "n_unused")][task].append(sum(g["labels"][c] == "unused" for c in cand))
            R[(mask, fam, ex, "flags_unused")][task].append(float("tcp.flags" in cand and g["labels"]["tcp.flags"] == "unused"))
        # three references on the same candidate set
        refs = {"accuracy": {x: ("necessary" if g["summary"][x]["Nacc"] > 0.05 else "unused") for x in fields},
                "single floor": g["labels_legacy"], "matched": g["labels"]}
        for rn, lab in refs.items():
            for ex, A in attrs.items():
                if ex.startswith("Oracle"):
                    continue
                a = EX2.audit_v3(A, gt, named_frac=0.2, labels=lab)
                for m in ("fc", "auroc", "chance", "n_used", "recall"):
                    REF[(mask, fam, rn, ex, m)][task].append(a.get(m, np.nan))
            # the legacy curves scored all fields; keep that variant for comparison
            if rn != "matched":
                for ex, A in attrs.items():
                    if ex.startswith("Oracle"):
                        continue
                    gall = dict(gt, candidates=fields)
                    a = EX2.audit_v3(A, gall, named_frac=0.2, labels=lab)
                    for m in ("fc", "chance"):
                        REF[(mask, fam, rn + " (all fields)", ex, m)][task].append(a.get(m, np.nan))

tm = lambda bt: {t: float(np.nanmean(v)) for t, v in bt.items()}
S = {"tasks": {}, "ref": {}, "train": {}}
for key, bt in R.items():
    S["tasks"]["|".join(key)] = tm(bt)
for key, bt in REF.items():
    S["ref"]["|".join(key)] = tm(bt)
for k, v in TRAIN.items():
    S["train"][f"{k[0]}|{k[1]}"] = v
def src_means(tmeans):
    by = defaultdict(list)
    for t, v in tmeans.items():
        by[SOURCE[t]].append(v)
    return {s: float(np.mean(v)) for s, v in by.items()}
S["sources"] = {k: src_means(v) for k, v in S["tasks"].items()}
json.dump(S, open(out + ".json", "w"), indent=1)
nec = {f"{op}|{fam}": float(np.mean([np.mean(v) for v in bt.values()])) for (op, fam), bt in NEC.items()}
json.dump(nec, open(os.path.join(os.path.dirname(out), "refop_necessary.json"), "w"), indent=1)

# ---- markdown summary
L = [f"# Round-4 rescoring ({prefix})", ""]
for mask in ("ip", "none"):
    for fam in ("cnn", "rf", "xgb"):
        exs = sorted({k[2] for k in R if k[0] == mask and k[1] == fam})
        if not exs:
            continue
        tasks = [t for t in TASKS if t in R[(mask, fam, exs[0], "fc@0.2")]]
        L += [f"## {fam.upper()}, mask={mask}: FC / chance / AUROC per task (naming cut 20%)", "",
              "| explainer | " + " | ".join(tasks) + " | mean FC | mean chance | tasks FC<chance | mean AUROC | recall | oracle-relative recall | FC@5% | recall@5% |",
              "|---" * (len(tasks) + 8) + "|"]
        for ex in exs:
            fc = S["tasks"][f"{mask}|{fam}|{ex}|fc@0.2"]; ch = S["tasks"][f"{mask}|{fam}|{ex}|chance@0.2"]
            au = S["tasks"][f"{mask}|{fam}|{ex}|auroc@0.2"]
            cells = [f"{fc[t]:.2f}/{ch[t]:.2f}/{au[t]:.2f}" for t in tasks]
            below = sum(fc[t] < ch[t] - 1e-9 for t in tasks)
            rr = S["tasks"][f"{mask}|{fam}|{ex}|relrec@0.2"]; rc = S["tasks"][f"{mask}|{fam}|{ex}|recall@0.2"]
            f5 = S["tasks"][f"{mask}|{fam}|{ex}|fc@0.05"]; r5 = S["tasks"][f"{mask}|{fam}|{ex}|recall@0.05"]
            mean = lambda x: np.nanmean([x[t] for t in tasks])
            L.append(f"| {ex} | " + " | ".join(cells) + f" | {mean(fc):.2f} | {mean(ch):.2f} | {below}/{len(tasks)} | {mean(au):.2f} | "
                     f"{mean(rc):.2f} | {mean(rr):.2f} | {mean(f5):.2f} | {mean(r5):.2f} |")
        L.append("")
# by source, CNN masked
L += ["## CNN, IP masked: by data source (mean of the source's task means)", ""]
exs = sorted({k[2] for k in R if k[0] == "ip" and k[1] == "cnn"})
srcs = [s for s in ("ISCX VPN", "ISCX non-VPN", "USTC", "VNAT") if s in S["sources"].get(f"ip|cnn|{exs[0]}|fc@0.2", {})]
L += ["| explainer | " + " | ".join(f"{s} FC/chance/AUROC" for s in srcs) + " |", "|---" * (len(srcs) + 1) + "|"]
for ex in exs:
    fc, ch, au = (S["sources"][f"ip|cnn|{ex}|{m}@0.2"] for m in ("fc", "chance", "auroc"))
    L.append(f"| {ex} | " + " | ".join(f"{fc[s]:.2f}/{ch[s]:.2f}/{au[s]:.2f}" for s in srcs) + " |")
# references on one candidate set
L += ["", "## Three references, CNN IP masked, scored on the same candidate set (naming cut 20%)", "",
      "| reference | used/cand | chance | " + " | ".join(exs[:-0 or None]) + " (FC / AUROC) |", "|---" * (3 + len(exs)) + "|"]
for rn in ("accuracy", "single floor", "matched"):
    nu = np.mean(list(tm(REF[("ip", "cnn", rn, "Saliency", "n_used")]).values()))
    ch = np.mean(list(tm(REF[("ip", "cnn", rn, "Saliency", "chance")]).values()))
    cells = []
    for ex in exs:
        if ex.startswith("Oracle"):
            cells.append("-"); continue
        fc = np.mean(list(tm(REF[("ip", "cnn", rn, ex, "fc")]).values())); au = np.nanmean(list(tm(REF[("ip", "cnn", rn, ex, "auroc")]).values()))
        cells.append(f"{fc:.2f}/{au:.2f}")
    L.append(f"| {rn} | {nu:.1f} | {ch:.2f} | " + " | ".join(cells) + " |")
for rn in ("accuracy (all fields)", "single floor (all fields)"):
    ch = np.mean(list(tm(REF[("ip", "cnn", rn, "Saliency", "chance")]).values()))
    cells = ["-" if ex.startswith("Oracle") else f"{np.mean(list(tm(REF[('ip', 'cnn', rn, ex, 'fc')]).values())):.2f}" for ex in exs]
    L.append(f"| {rn} | | {ch:.2f} | " + " | ".join(cells) + " |")
if TRAIN:
    L += ["", "## CNN training (early stopping)", ""]
    for k, v in sorted(TRAIN.items()):
        L.append(f"- {k[0]} {k[1]}: best epoch " + ", ".join(str(x['best_epoch']) for x in v) + "; acc " + ", ".join(f"{x['acc']:.3f}" for x in v))
open(out + ".md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
