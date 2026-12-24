"""Round 5: build a results tree in the round-4 layout in which every byte explainer's field scores use
ONE byte-to-field rule, so the round-4 table and statistics scripts run unchanged on it.

  real/      CNN block from the round-5 rerun (byte scores -> rule), tree models and the reference-
             operator study from round 4 (the reference is reused only if the retrained CNN is
             identical, which the round-5 run records); VNAT entirely from round 5
  synthetic/ round-5 runs (rule from byte scores); round-4 runs give mean and exact sum
  etbert/, yatc/  round-5 runs (rule from byte scores)
  e5/        round-5 deletion runs: the explainers ordered by this rule keep their plain names

File names follow the round-4 patterns (real_v4_*, audit_v3_*, etbert_v3_*, yatc_v3_*, e5v4_*).

Usage (from the Experiments folder):
  python analysis/derive_rule_root.py RULE OUT_ROOT --real5 DIR --real4 DIR [--synth DIR] [--etbert DIR]
         [--yatc DIR] [--e5 DIR] [--copy-stats DIR]
"""
import argparse, glob, json, os, shutil, sys
import numpy as np
sys.path.insert(0, os.getcwd())
from benchmark import explainers_v2 as EX2
from benchmark.explainers import BYTE_FIELD_OFFSETS
from realdata_v2 import fieldmap as FM
sys.path.insert(0, os.path.join(os.getcwd(), "analysis"))
from r5_models import synth_fields


def _gt(g):
    return {"fields": g["fields"], "labels": g["labels"], "candidates": g["candidates"], "summary": g["summary"]}


def audits(attrs, g, local_dp):
    gt = _gt(g)
    out = {"audit": {k: EX2.audit_v3(v, gt) for k, v in attrs.items()}}
    if "labels_legacy" in g:
        out["audit_legacy"] = {k: EX2.audit_v2(v, dict(gt, labels=g["labels_legacy"], local_dp=local_dp))
                               for k, v in attrs.items()}
    if "labels_direct" in g:
        out["audit_direct"] = {k: EX2.audit_v3(v, gt, labels=g["labels_direct"]) for k, v in attrs.items()}
    return out


def cnn_attrs(z, fields, rule):
    maps = z["maps_gt"]
    byte = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("cnn_byte::")}
    stored = {k.split("::", 1)[1]: np.atleast_2d(z[k]) for k in z.files if k.startswith("cnn_attr::")}
    occ = {k: v for k, v in stored.items() if k.startswith("Occlusion")}
    if byte:
        d = {k: FM.regions_to_fields(v, maps[:len(v)], fields, rule) for k, v in byte.items()}
        d.update(occ)
        return d
    if rule == "mean":
        return stored
    if rule == "sum":
        cnt = np.stack([(maps == FM.RID[f]).sum(1) for f in fields], 1)
        return {k: (v if k.startswith("Occlusion") else v * np.maximum(cnt[:len(v)], 1)) for k, v in stored.items()}
    raise ValueError(f"no byte scores saved for rule {rule}")


def real(rule, out, real5, real4):
    os.makedirs(os.path.join(out, "real"), exist_ok=True)
    n = 0
    for f in sorted(glob.glob(os.path.join(real5, "real_v5_*.json"))):
        r5 = json.load(open(f)); z5 = np.load(f[:-5] + ".npz")
        task, mask, seed = r5["task"], r5["mask"], r5["seed"]
        name = f"real_v4_{task}_{mask}_seed{seed}"
        rec = dict(r5)
        arr = {k: z5[k] for k in z5.files if not k.startswith(("cnn_byte::", "cnn_attr::"))}
        if task != "vnat_apps":
            p4 = os.path.join(real4, name + ".json")
            r4 = json.load(open(p4)); z4 = np.load(p4[:-5] + ".npz")
            for fam in ("rf", "xgb"):
                if fam in r4:
                    rec[fam] = r4[fam]; rec[f"{fam}_gt_reused"] = r4.get(f"{fam}_gt_reused")
                    arr.update({k: z4[k] for k in z4.files if k.startswith(f"{fam}_")})
            if "refop" in r4:
                rec["refop"] = r4["refop"]
                if not r5.get("cnn_gt_reused"):  # a different CNN: its reference-operator labels do not apply
                    for op in rec["refop"]:
                        rec["refop"][op].pop("cnn", None)
        g = rec["cnn"]["gt"]
        A = cnn_attrs(z5, g["fields"], rule)
        rec["cnn"] = dict(rec["cnn"], **audits(A, g, z5["cnn_local_dp"]))
        rec["cnn"].pop("audit_agg", None)
        rec["rule"] = rule
        if "refop" in rec:
            for op, byfam in rec["refop"].items():
                if "cnn" in byfam:
                    v = byfam["cnn"]
                    gto = {"fields": g["fields"], "labels": v["labels"], "candidates": v["candidates"], "summary": v["summary"]}
                    v["audit"] = {k: EX2.audit_v3(a, gto) for k, a in A.items()}
        arr.update({f"cnn_attr::{k}": v for k, v in A.items()})
        json.dump(rec, open(os.path.join(out, "real", name + ".json"), "w"), indent=1)
        np.savez_compressed(os.path.join(out, "real", name + ".npz"), **arr)
        n += 1
    return n


def synthetic(rule, out, d):
    os.makedirs(os.path.join(out, "synthetic"), exist_ok=True)
    n = 0
    # round-5 runs first; round-4 files (training-length sweep, cells not rerun) fill the rest
    v5 = sorted(glob.glob(os.path.join(d, "audit_v5_*.json")))
    have = {os.path.basename(f).replace("audit_v5_", "audit_v3_") for f in v5}
    v4dir = os.environ.get("SYNTH_V4", "/home/user/results_v4/synthetic")
    files = v5 + [f for f in sorted(glob.glob(os.path.join(v4dir, "audit_v3_*.json")))
                  if os.path.basename(f) not in have and os.path.abspath(v4dir) != os.path.abspath(d)]
    if not v5:
        files = sorted(glob.glob(os.path.join(d, "audit_v3_*.json")))
    for f in files:
        base = os.path.basename(f).replace("audit_v5_", "audit_v3_")
        if not os.path.exists(f[:-5] + ".npz"):  # training-length sweep: no attributions saved, kept as is
            shutil.copy(f, os.path.join(out, "synthetic", base))
            continue
        r = json.load(open(f)); z = np.load(f[:-5] + ".npz")
        g = r["cnn"]["gt"]; fields = g["fields"]
        byte = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("cnn_byte::")}
        stored = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("cnn_attr::")}
        if byte:
            A = {k: synth_fields(v, fields, rule) for k, v in byte.items()}
        elif rule in ("mean", "sum"):
            L = np.array([float(len(BYTE_FIELD_OFFSETS.get(x, []))) for x in fields])
            A = {k: (np.atleast_2d(v) * (L if rule == "sum" else 1.0)) for k, v in stored.items() if not k.startswith("Occlusion")}
        else:
            continue
        A.update({k: v for k, v in stored.items() if k.startswith("Occlusion")})
        rec = dict(r); rec["cnn"] = dict(r["cnn"], **audits(A, g, z["cnn_local_dp"])); rec["cnn"].pop("audit_agg", None); rec["rule"] = rule
        arr = {k: z[k] for k in z.files if not k.startswith(("cnn_byte::", "cnn_attr::"))}
        arr.update({f"cnn_attr::{k}": v for k, v in A.items()})
        json.dump(rec, open(os.path.join(out, "synthetic", base), "w"), indent=1)
        np.savez_compressed(os.path.join(out, "synthetic", base[:-5] + ".npz"), **arr)
        n += 1
    return n


def transformer(rule, out, d, model, prefix5, prefix_old):
    os.makedirs(os.path.join(out, model), exist_ok=True)
    n = 0
    for f in sorted(glob.glob(os.path.join(d, f"{prefix5}_*.json"))):
        r = json.load(open(f)); z = np.load(f[:-5] + ".npz")
        g = r[model]["gt"]; fields = g["fields"]; maps = z["maps_gt"]
        byte = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("byte::")}
        A = {k: FM.regions_to_fields(v, maps[:len(v)], fields, rule) for k, v in byte.items()}
        rec = dict(r); rec[model] = dict(r[model], **audits(A, g, z["local_dp"])); rec[model].pop("audit_agg", None); rec["rule"] = rule
        base = os.path.basename(f).replace(prefix5, prefix_old)
        arr = {k: z[k] for k in z.files if not k.startswith(("byte::", "attr::"))}
        arr.update({f"attr::{k}": v for k, v in A.items()})
        json.dump(rec, open(os.path.join(out, model, base), "w"), indent=1)
        np.savez_compressed(os.path.join(out, model, base[:-5] + ".npz"), **arr)
        n += 1
    return n


def e5(rule, out, d):
    os.makedirs(os.path.join(out, "e5"), exist_ok=True)
    n = 0
    for f in sorted(glob.glob(os.path.join(d, "e5v5_*.json"))):
        r = json.load(open(f))
        tag = f" [{rule}]"
        for fam in ("cnn",):
            e = r[fam]
            names = list(e["audit_halfA"])
            has = any(k.endswith(tag) for k in names)
            if rule != "mean" and not has:
                continue
            keep = {}
            for k in names:
                if rule == "mean" and "[" not in k:
                    keep[k] = k
                elif rule != "mean" and k.endswith(tag):
                    keep[k] = k[:-len(tag)]
            e["audit_halfA"] = {keep[k]: v for k, v in e["audit_halfA"].items() if k in keep}
            e["orders"] = {keep.get(k, k): v for k, v in e["orders"].items() if k in keep or k == "ORACLE"}
            for op, dd in e["deletion"].items():
                e["deletion"][op] = {keep.get(k, k): v for k, v in dd.items() if k in keep or k in ("ORACLE", "RANDOM")}
            ex = list(e["audit_halfA"])
            e["ranking"] = {op: sorted(ex, key=lambda x: -e["deletion"][op][x]["aopc_out"]) for op in e["deletion"]}
        r["rule"] = rule
        json.dump(r, open(os.path.join(out, "e5", os.path.basename(f).replace("e5v5_", "e5v4_")), "w"), indent=1)
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rule", choices=FM.AGGREGATIONS)
    ap.add_argument("out")
    ap.add_argument("--real5", required=True)
    ap.add_argument("--real4", required=True)
    ap.add_argument("--synth", default="")
    ap.add_argument("--etbert", default="")
    ap.add_argument("--yatc", default="")
    ap.add_argument("--e5", default="")
    a = ap.parse_args()
    print("real", real(a.rule, a.out, a.real5, a.real4))
    if a.synth:
        print("synthetic", synthetic(a.rule, a.out, a.synth))
    if a.etbert:
        print("etbert", transformer(a.rule, a.out, a.etbert, "etbert", "etbert_v5", "etbert_v3"))
    if a.yatc:
        print("yatc", transformer(a.rule, a.out, a.yatc, "yatc", "yatc_v5", "yatc_v3"))
    if a.e5:
        print("e5", e5(a.rule, a.out, a.e5))


if __name__ == "__main__":
    main()
