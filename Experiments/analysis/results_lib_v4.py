"""Round-3 results in one long table (one row per run x model x explainer), with the round-3 audit
(candidates only: fc, recall, chance, prec_at_k, auroc, f1) beside the legacy single-floor FC."""
import glob, json, os, re
import numpy as np
import pandas as pd

ROOT = os.environ.get("RESULTS4", "/home/user/results_v4")

TASK_NAMES = {"iscx2": "ISCX 2", "iscx_vpn_apps": "ISCX 9 apps", "iscx_nonvpn_apps": "ISCX non-VPN apps",
              "ustc2": "USTC 2", "ustc_malware": "USTC 9 fam.", "ustc_all": "USTC 18 classes"}
TASK_ORDER = ["ISCX 2", "ISCX 9 apps", "ISCX non-VPN apps", "USTC 2", "USTC 9 fam.", "USTC 18 classes"]
KEYS = ("fc", "fc_strict", "recall", "chance", "prec_at_k", "auroc", "f1", "mass_unused", "rho_excess",
        "n_named", "n_cand", "n_used")


def _labels(gt):
    lab = gt.get("labels", {})
    cand = gt.get("candidates", list(lab))
    return {k: lab[k] for k in cand if k in lab}


def _block_rows(base, block, audit_key="audit"):
    gt = block.get("gt", {})
    lab = _labels(gt)
    nn = sum(v == "necessary" for v in lab.values()); nr = sum(v == "redundant" for v in lab.values())
    leg = block.get("audit_legacy", {})
    for ex, a in block.get(audit_key, {}).items():
        row = dict(base, explainer=ex, n_nec=nn, n_red=nr,
                   used=",".join(k for k, v in lab.items() if v != "unused"),
                   named=",".join(a.get("named", [])),
                   fc_legacy=leg.get(ex, {}).get("fc_v2_unused"))
        row.update({k: a.get(k) for k in KEYS})
        yield row


def load_real(pattern="real/real_v4_*.json"):
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, pattern))):
        r = json.load(open(f))
        for fam in ("cnn", "rf", "xgb"):
            if fam in r:
                base = {"group": "real", "task": TASK_NAMES.get(r["task"], r["task"]), "mask": r["mask"],
                        "seed": int(r["seed"]), "model": fam, "acc": r[fam].get("test_acc"), "file": f}
                rows += list(_block_rows(base, r[fam]))
    return pd.DataFrame(rows)


def load_refop(pattern="real/real_v4_*.json"):
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, pattern))):
        r = json.load(open(f))
        for op, per in r.get("refop", {}).items():
            for fam, blk in per.items():
                lab = {k: blk["labels"][k] for k in blk.get("candidates", blk["labels"])}
                for ex, a in blk["audit"].items():
                    row = {"group": "refop", "operator": op, "task": TASK_NAMES.get(r["task"], r["task"]),
                           "mask": r["mask"], "seed": int(r["seed"]), "model": fam, "explainer": ex,
                           "n_used": sum(v != "unused" for v in lab.values())}
                    row.update({k: a.get(k) for k in KEYS})
                    rows.append(row)
    return pd.DataFrame(rows)


def load_synth(pattern="synthetic/audit_v3_*_converge_seed*.json"):
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, pattern))):
        r = json.load(open(f))
        for fam in ("cnn", "rf"):
            if fam in r:
                base = {"group": "synthetic", "data": r.get("data", "binary"), "p": float(r["p"]),
                        "seed": int(r["seed"]), "model": fam, "acc": r[fam].get("test_acc", r[fam].get("gt", {}).get("acc")),
                        "train": r.get(f"{fam}_train", r[fam].get("train")), "file": f}
                rows += list(_block_rows(base, r[fam]))
    return pd.DataFrame(rows)


def load_sweep(pattern="synthetic/audit_v3_*_sweep_seed*.json"):
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, pattern))):
        r = json.load(open(f))
        for st, blk in r.get("sweep", {}).items():
            lab = {k: blk["labels"][k] for k in blk.get("candidates", blk["labels"])}
            for ex, a in blk["audit"].items():
                row = {"group": "sweep", "data": r.get("data", "binary"), "p": float(r["p"]), "seed": int(r["seed"]),
                       "steps": int(st), "model": "cnn", "explainer": ex, "acc": blk.get("acc"),
                       "used": ",".join(k for k, v in lab.items() if v != "unused"),
                       "fc_legacy": blk.get("audit_legacy", {}).get(ex, {}).get("fc_v2_unused")}
                row.update({k: a.get(k) for k in KEYS})
                rows.append(row)
    return pd.DataFrame(rows)


def load_model(pattern, key, group):
    """ET-BERT (key 'etbert') or YaTC (key 'yatc') round-3 runs."""
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, pattern))):
        r = json.load(open(f))
        blk = r.get(key)
        if blk is None:
            continue
        base = {"group": group, "task": TASK_NAMES.get(r["task"], r["task"]),
                "variant": r.get("variant", r.get("mask")), "seed": int(r["seed"]), "epochs": r.get("epochs"),
                "model": key, "acc": r.get("test_acc", blk.get("test_acc")), "file": f}
        rows += list(_block_rows(base, blk))
    return pd.DataFrame(rows)


def summarize(df, by, metrics=("fc", "chance", "recall", "auroc")):
    g = df.groupby(by)
    out = g[list(metrics)].agg(["mean", "std"])
    out["n"] = g.size()
    return out


if __name__ == "__main__":
    for name, d in (("real", load_real()), ("refop", load_refop()), ("synthetic", load_synth()),
                    ("sweep", load_sweep()), ("etbert", load_model("etbert/etbert_v3_*.json", "etbert", "etbert")),
                    ("yatc", load_model("yatc/yatc_v3_*.json", "yatc", "yatc"))):
        print(name, len(d))
