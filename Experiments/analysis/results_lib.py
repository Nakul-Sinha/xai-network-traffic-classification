"""Load every audit result of the revision into one long table (one row per run x model x explainer)."""
import glob, json, os, re
import numpy as np
import pandas as pd

ROOT = os.environ.get("RESULTS", "/home/user/results_v2")

TASK_NAMES = {"iscx2": "ISCX 2", "iscx_vpn_apps": "ISCX 9 apps", "ustc2": "USTC 2",
              "ustc_malware": "USTC 9 fam.", "ustc_all": "USTC 18 classes", "cicids": "CIC-IDS2017"}


def _gtcounts(gt):
    lab = gt.get("labels", {})
    return (sum(v == "necessary" for v in lab.values()), sum(v == "redundant" for v in lab.values()))


def _rows(group, setting, variant, seed, fam, block, path, run_acc=None):
    acc = block.get("test_acc", run_acc if run_acc is not None else block.get("gt", {}).get("acc"))
    nn, nr = _gtcounts(block.get("gt", {}))
    for ex, r in block.get("audit", {}).items():
        yield {"group": group, "setting": setting, "variant": variant, "seed": seed, "model": fam,
               "explainer": ex, "fc": r.get("fc_v2_unused"), "fc_acc": r.get("fc_v1_acc"),
               "fc_strict": r.get("fc_v2_not_necessary"), "auroc": r.get("auroc_used_vs_unused"),
               "mass": r.get("mass_on_unused"), "rho": r.get("rho_Nout"),
               "local_rho": r.get("local_rho_mean"), "acc": acc, "n_nec": nn, "n_red": nr,
               "named": ",".join(r.get("named", [])), "file": path}


def load(sources=None):
    rows = []
    spec = sources or SOURCES
    for group, pattern, parse in spec:
        for f in sorted(glob.glob(os.path.join(ROOT, pattern))):
            r = json.load(open(f))
            meta = parse(os.path.basename(f), r)
            if meta is None:
                continue
            setting, variant, seed = meta
            for fam in ("cnn", "rf", "xgb", "etbert", "yatc"):
                if fam in r:
                    rows += list(_rows(group, setting, variant, seed, fam, r[fam], f, r.get("test_acc")))
    return pd.DataFrame(rows)


def _synth(name, r):
    m = re.match(r"audit_v2_(?:(xor|4class)_)?p(\d\d)(?:_x)?_seed(\d+)\.json", name)
    if not m:
        return None
    return f"p={int(m.group(2)) / 10:.1f}", m.group(1) or "binary", int(m.group(3))


def _real(name, r):
    return TASK_NAMES.get(r["task"], r["task"]), r["mask"], int(r["seed"])


def _etbert(name, r):
    return TASK_NAMES.get(r["task"], r["task"]), r["variant"], int(r["seed"])


def _flow(name, r):
    return "CIC-IDS2017", "flows", int(r["seed"])


SOURCES = [
    ("synthetic", "synthetic/audit_v2_p*_seed*.json", _synth),
    ("synthetic_x", "synthetic_x/audit_v2_p*_x_seed*.json", _synth),
    ("xor", "synth3/xor/audit_v2_xor_*_seed*.json", _synth),
    ("4class", "synth3/4class/audit_v2_4class_*_seed*.json", _synth),
    ("real", "real_relabel/real_v2_*.json", _real),
    ("real_x", "real_x/real_v2*_*.json", _real),
    ("etbert", "etbert_relabel/etbert_v2_*.json", _etbert),
    ("etbert_long", "etbert_long/etbert_v2_*.json", _etbert),
    ("yatc", "yatc/yatc_v2_*.json", _real),
    ("flow", "flow/flow_v2_*.json", _flow),
]


if __name__ == "__main__":
    df = load()
    print(df.groupby(["group", "model"]).size())
