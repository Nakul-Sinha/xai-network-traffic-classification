"""Round 8: the numbers the text quotes, from the r8_controls.py and ts_gap_r8.py outputs.
Usage: r8_numbers.py CNN.json [MLP.json] [YATC.json] [--gap GAP.json ...]"""
import json, sys
import numpy as np

args = sys.argv[1:]
cut = args.index("--gap") if "--gap" in args else len(args)
paths, gaps = args[:cut], args[cut + 1:]
names = ["cnn", "mlp", "yatc"]
D = {n: json.load(open(p)) for n, p in zip(names, paths)}
DB = ["IG, data baseline", "DeepSHAP", "KernelSHAP"]


def rng(vals, pct=False):
    a, b = min(vals), max(vals)
    f = (lambda x: f"{100 * x:.0f}") if pct else (lambda x: f"{x:.2f}")
    return f(a) if f(a) == f(b) else f"{f(a)}--{f(b)}"


for n, d in D.items():
    S, runs = d["summary"]["scores"], d["runs"]
    T = d["summary"]["tasks"]
    print(f"== {n}: {len(runs)} runs, tasks {T}; same sample {d['summary']['same_sample']}")
    print("  unused per run:", min(r["n_unused"] for r in runs), "to", max(r["n_unused"] for r in runs))
    g = lambda k, q: S[k][q]
    for k in ("length|-", "change size|sum", "change size|mean", "spread|sum", "spread|mean"):
        if k in S:
            pc = S[k]["pairs_pooled_count"]
            print(f"  {k:18s} AUROC {g(k,'auroc'):.2f} rho {g(k,'rho'):.2f} top1 {g(k,'top1'):.2f} pairs {pc[0]:.0f}/{pc[1]}"
                  f" ({pc[0] / max(pc[1], 1):.2f}) per task AUROC {[round(v, 2) for v in S[k]['auroc_task'].values()]}")
    for rule in ("sum", "signed_sum", "mean"):
        ks = [f"{e}|{rule}" for e in DB if f"{e}|{rule}" in S]
        if not ks:
            continue
        pcs = [S[k]["pairs_pooled_count"] for k in ks]
        print(f"  data-baseline {rule}: AUROC {rng([g(k,'auroc') for k in ks])}, rho {rng([g(k,'rho') for k in ks])}, "
              f"top1 {rng([g(k,'top1') for k in ks], True)}%, pairs {rng([p[0] / p[1] for p in pcs], True)}% of {pcs[0][1]}, "
              f"pairs source mean {rng([S[k]['pairs_source_mean'] for k in ks], True)}%, "
              f">length {[S[k].get('beats length') for k in ks]}, >change size {[S[k].get('beats change size') for k in ks]}, "
              f"rho>cs {[S[k].get('rho above change size') for k in ks]}, rho>len {[S[k].get('rho above length') for k in ks]}, "
              f">cs @cuts {[[S[k].get(f'beats change size@{c}') for c in ('0.02', '0.05', '0.1', '0.2')] for k in ks]}")
        # tasks where the best data-baseline method is within 0.01 of change size or below it
        if "change size|sum" in S:
            close = [t for t in T if max(S[k]["auroc_task"][t] for k in ks) - S["change size|sum"]["auroc_task"][t] <= 0.01]
            print(f"     tasks where change size (sum) is within 0.01 of the best {rule} data-baseline method: {close}")
    for k in ("Saliency|mean", "Saliency|sum", "Saliency|signed_sum", "Saliency x spread|mean", "Saliency x spread|sum",
              "Saliency x spread|signed_sum", "LIME|sum", "Occlusion|-", "IntegratedGradients|sum", "Grad x Input|sum", "SmoothGrad|sum"):
        if k in S:
            o = S[k]; pc = o["pairs_pooled_count"]
            print(f"  {k:30s} AUROC {o['auroc']:.2f} rho {o['rho']:.2f} top1 {o['top1']:.2f} pairs {pc[0]:.0f}/{pc[1]} "
                  f">len {o.get('beats length')} >cs {o.get('beats change size')} rho>cs {o.get('rho above change size')} "
                  f">spread {o.get('beats spread')}")
    if n == "yatc":
        print("  pad share:", {t: {e: round(x, 2) for e, x in v.items()} for t, v in d["summary"]["pad_share"].items()})
for p in gaps:
    G = json.load(open(p))
    for t, g in G.items():
        print(f"== gap {t}: balanced {g.get('balanced')}")
        for lab, b in g.get("bins", {}).items():
            print(f"  {lab}: {b['recordings']} recordings, {b['rows']} rows, {b['classes']}, option {b['option@option']:.2f}, "
                  f"header {b['header@option']:.2f}, no ts {b['header_no_ts@option']:.2f}")
