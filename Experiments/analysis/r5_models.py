"""Round-5 aggregation study for ET-BERT, YaTC and the synthetic CNN.

Field scores are recomputed under the five byte-to-field rules from the saved byte scores (round-5
runs). Earlier runs give the mean and the exact sum only (ET-BERT keeps its byte map; the synthetic
layout is fixed). Reports FC / chance / AUROC / recall (naming cut 20%), the top-1 rate, AUROC without
the payload, concordance on equal-length (used, unused) pairs and the AUROC of a length-only explainer.

Usage (from the Experiments folder):
  python analysis/r5_models.py OUT_PREFIX [--etbert GLOB] [--yatc GLOB] [--synth GLOB]
"""
import argparse, glob, json, os, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.getcwd())
from benchmark import explainers_v2 as EX2
from benchmark.explainers import BYTE_FIELD_OFFSETS
from realdata_v2 import fieldmap as FM
sys.path.insert(0, os.path.join(os.getcwd(), "analysis"))
from r5_analysis import extra_scores, length_scores, RULES

SYN_RULE = {"mean": lambda x: np.abs(x).mean(1), "sum": lambda x: np.abs(x).sum(1), "max": lambda x: np.abs(x).max(1),
            "l2": lambda x: np.sqrt((x ** 2).sum(1)), "signed_sum": lambda x: np.abs(x.sum(1))}


def synth_fields(byte, fields, rule):
    b = np.asarray(byte, dtype=np.float64)
    return np.stack([SYN_RULE[rule](b[:, [i for i in BYTE_FIELD_OFFSETS[f] if i < b.shape[1]]]) for f in fields], 1)


def map_lengths(maps, fields):
    cnt = np.stack([(maps == FM.RID[f]).sum(1) for f in fields], 1).astype(float)
    return np.array([cnt[cnt[:, j] > 0, j].mean() if (cnt[:, j] > 0).any() else 0.0 for j in range(len(fields))])


def score_all(by_rule, gt, lengths, sink, key):
    rng = np.random.default_rng(0)
    for rule, attrs in by_rule.items():
        for ex, A in attrs.items():
            au = EX2.audit_v3(A, gt)
            for m in ("fc", "recall", "auroc", "chance", "n_named"):
                sink[key + (rule, ex, m)].append(au.get(m, np.nan))
            for m, v in extra_scores(A, gt, lengths).items():
                sink[key + (rule, ex, m)].append(v)
    sink[key + ("-", "-", "length_auroc")].append(length_scores(gt, lengths, rng))


def gt_of(block):
    g = block["gt"]
    return {"fields": g["fields"], "labels": g["labels"], "candidates": g["candidates"], "summary": g["summary"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--etbert", default="")
    ap.add_argument("--yatc", default="")
    ap.add_argument("--synth", default="")
    a = ap.parse_args()
    S = defaultdict(list)  # (model, task, variant, rule, ex, metric) -> values over seeds
    for f in sorted(glob.glob(a.etbert)) if a.etbert else []:
        if not f.endswith(".json"):
            continue
        r = json.load(open(f)); z = np.load(f[:-5] + ".npz"); gt = gt_of(r["etbert"]); fields = gt["fields"]
        byte = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("byte::")}
        maps = z["maps_gt"]
        if byte:
            by_rule = {ru: {k: FM.regions_to_fields(v, maps[:len(v)], fields, ru) for k, v in byte.items()} for ru in RULES}
        else:
            att = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("attr::")}
            cnt = lambda n: np.maximum(np.stack([(maps[:n] == FM.RID[x]).sum(1) for x in fields], 1), 1)
            by_rule = {"mean": att, "sum": {k: v * cnt(len(v)) for k, v in att.items()}}
        score_all(by_rule, gt, map_lengths(maps, fields), S, ("etbert", r["task"], r["variant"]))
    for f in sorted(glob.glob(a.yatc)) if a.yatc else []:
        if not f.endswith(".json"):
            continue
        r = json.load(open(f)); z = np.load(f[:-5] + ".npz"); gt = gt_of(r["yatc"]); fields = gt["fields"]
        if "maps_gt" not in z.files:
            continue  # round-3 runs saved no byte map
        maps = z["maps_gt"]
        byte = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("byte::")}
        by_rule = {ru: {k: FM.regions_to_fields(v, maps[:len(v)], fields, ru) for k, v in byte.items()} for ru in RULES}
        score_all(by_rule, gt, map_lengths(maps, fields), S, ("yatc", r["task"], r["mask"]))
    for f in sorted(glob.glob(a.synth)) if a.synth else []:
        if not f.endswith(".json") or "converge" not in f:
            continue
        r = json.load(open(f)); z = np.load(f[:-5] + ".npz"); gt = gt_of(r["cnn"]); fields = gt["fields"]
        lengths = np.array([float(len(BYTE_FIELD_OFFSETS.get(x, []))) for x in fields])
        byte = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("cnn_byte::")}
        if byte:
            by_rule = {ru: {k: synth_fields(v, fields, ru) for k, v in byte.items()} for ru in RULES}
        else:
            att = {k.split("::", 1)[1]: np.atleast_2d(z[k]) for k in z.files if k.startswith("cnn_attr::") and "Occlusion" not in k}
            by_rule = {"mean": att, "sum": {k: v * np.maximum(lengths, 1) for k, v in att.items()}}
        name = os.path.basename(f)
        data = name.split("_")[2]; p = name.split("_")[3]
        score_all(by_rule, gt, lengths, S, ("synth", data, p))
    out = {"|".join(map(str, k)): {"mean": float(np.nanmean(v)) if np.isfinite(v).any() else float("nan"), "n": len(v)}
           for k, v in S.items()}
    json.dump(out, open(a.out + ".json", "w"), indent=1)
    L = ["# Round-5 aggregation study: ET-BERT, YaTC, synthetic CNN", "",
         "Cells: FC / chance / AUROC / recall; then top-1 / equal-length pairs. Mean over seeds.", ""]
    cells = sorted({k[:3] for k in S})
    for c in cells:
        rules = [ru for ru in RULES if any(k[:4] == c + (ru,) for k in S)]
        exs = sorted({k[4] for k in S if k[:3] == c and k[3] != "-"})
        la = out.get("|".join(map(str, c + ("-", "-", "length_auroc"))), {}).get("mean", np.nan)
        L += [f"## {' / '.join(map(str, c))} (length-only AUROC {la:.2f})", "",
              "| explainer | " + " | ".join(rules) + " |", "|---" * (len(rules) + 1) + "|"]
        for ex in exs:
            q = lambda ru, m: out.get("|".join(map(str, c + (ru, ex, m))), {}).get("mean", np.nan)
            L.append(f"| {ex} | " + " | ".join(
                f"{q(ru, 'fc'):.2f} / {q(ru, 'chance'):.2f} / {q(ru, 'auroc'):.2f} / {q(ru, 'recall'):.2f}; "
                f"{q(ru, 'top1'):.2f} / {q(ru, 'pairs_eq'):.2f}" for ru in rules) + " |")
        L.append("")
    open(a.out + ".md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
