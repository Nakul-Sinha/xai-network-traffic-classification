"""Round 8: model-free controls and saliency x spread for the byte models.

For each run of a byte model with addresses masked (the CNN of results_v5/real, or the MLP of results_v6/mlp),
this script rebuilds the run's sample from the prep cache ({CACHE}/{task}_v3.pkl, written by
`run_real_v2.py prep`), the run's flow split and the model inputs, and scores against the run's reference:

  controls that ignore the model
    length        the field's number of bytes in the window, averaged over the audited packets (the paper's
                  length-only explainer);
    change size   how far the reference moves the field in input space: the field's bytes are replaced by the
                  same field of 8 random packets that carry it, and the absolute byte differences are averaged
                  over the 8 draws and summed (or averaged) over the field; mean over the audited packets;
    spread        the standard deviation of each input byte over the training packets, summed (or averaged)
                  within the field;
  explainers      every saved byte explainer under the five pooling rules, occlusion, and
    saliency x spread  the per-byte saliency multiplied by that byte's training spread.

Metrics per run and scorer: AUROC of used against unused candidates, false confidence at the 20% naming cut,
Spearman correlation with the excess over the candidates, top-1 (the scorer's first candidate has the largest
excess) and the equal-length pair concordance (counts). AUROC is also computed at the necessity cuts 2, 5, 10
and 20% (used = excess > 3 SE and > cut x largest excess). Aggregates: per task means and the mean of source
means; per-task counts of tasks on which a scorer's AUROC exceeds a control's; per-run counts of runs in which
its Spearman correlation exceeds a control's.

YaTC runs (results with a "yatc" block) are read the same way from the YaTC prep cache ({CACHE}/yatc_{task}.pkl):
the input is the flow's 1600-byte matrix, the change size replaces the field in every packet of the flow by the
same field of a random flow (packet k from packet k), and the share of each explainer's |score| that falls on
padding bytes is reported (no pooling rule counts padding: it is not a field).

With R8_DUMP=1 every run also keeps its candidates and the field scores of every scorer (round 11).

Usage (from the Experiments folder):
  python analysis/r8_controls.py OUT_PREFIX 'GLOB_OF_RUN_JSON' [CACHE_DIR]
"""
import glob, json, os, pickle, sys
from collections import defaultdict
import numpy as np
from scipy.stats import spearmanr
sys.path.insert(0, os.getcwd())
from realdata_v2 import fieldmap as FM, pcapio

SOURCE = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN", "ustc2": "USTC",
          "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT", "itc_apps": "ITC-Net"}
RULES = ("mean", "sum", "max", "l2", "signed_sum")
CUTS = (0.02, 0.05, 0.10, 0.20)
DRAWS = 8


def pool(B, maps, fields, rule):
    """(n, win) byte scores -> (len(fields),) field scores averaged over packets (the paper's regions_to_fields)."""
    return FM.regions_to_fields(B, maps[:len(B)], fields, rule).mean(0)


def change_size(Xall, Mall, gi, fields, rng):
    """(n_gt, win) per-byte |x - x'| for the reference's own change, x' = the field from a random packet."""
    m = Mall[gi]; Xg = Xall[gi]; out = np.zeros(m.shape, dtype=np.float64)
    for f in fields:
        i = FM.RID[f]
        have = np.where((Mall == i).any(1))[0]
        if not len(have):
            continue
        pos = {j: np.where(Mall[j] == i)[0] for j in have}
        for k in np.where((m == i).any(1))[0]:
            p = np.where(m[k] == i)[0]
            for j in rng.choice(have, DRAWS):
                q = pos[j]; n = max(len(p), len(q))
                a = np.zeros(n); b = np.zeros(n); a[:len(p)] = Xg[k, p]; b[:len(q)] = Xall[j, q]
                out[k, p] += np.abs(a - b)[:len(p)] / DRAWS
    return out


def metrics(s, used, E, L):
    s = np.asarray(s, float); out = {}
    p, n = s[used], s[~used]
    out["auroc"] = float(np.mean((p[:, None] > n[None]) + 0.5 * (p[:, None] == n[None]))) if len(p) and len(n) else np.nan
    named = s >= 0.2 * s.max() if s.max() > 0 else np.zeros(len(s), bool)
    out["fc"] = float((named & ~used).sum() / max(named.sum(), 1))
    out["rho"] = float(spearmanr(s, E).statistic) if np.ptp(s) > 0 else np.nan
    out["top1"] = float(np.argmax(s) == np.argmax(E))
    conc, k = 0.0, 0
    for a in np.where(used)[0]:
        for b in np.where(~used)[0]:
            if abs(L[a] - L[b]) < 0.5:
                conc += 1.0 if s[a] > s[b] else (0.5 if s[a] == s[b] else 0.0); k += 1
    out["pairs"] = [conc, k]
    return out


def auroc(used, s):
    p, n = s[used], s[~used]
    return float(np.mean((p[:, None] > n[None]) + 0.5 * (p[:, None] == n[None]))) if len(p) and len(n) else np.nan


def load_inputs(kind, task, mask, win, cache_dir, Xcache):
    """Model inputs and region maps of every packet (CNN, MLP) or flow (YaTC) of the task, and the run's split."""
    key = (kind, task, mask)
    if key not in Xcache:
        if kind == "yatc":  # YaTC: 5 packets x (80 header + 240 payload) bytes per flow, scaled to [-1, 1]
            from yatc_v2 import flows as FL
            d = pickle.load(open(os.path.join(cache_dir, f"yatc_{task}.pkl"), "rb"))
            X, M = FL.batch(d["flows"], mask)
            d = {"y": np.asarray(d["y"]), "fids": np.arange(len(d["flows"]))}
            Xall, Mall = X.reshape(len(X), -1).astype(np.float64), M
        else:
            d = pickle.load(open(os.path.join(cache_dir, f"{task}_v3.pkl"), "rb"))
            Xall = FM.windows(d["raws"], win, mask)
            Mall = np.stack([FM.region_map(x, win) for x in d["raws"]])
        Xcache.clear(); Xcache[key] = (d, Xall, Mall)
    return Xcache[key]


def run_one(f, cache_dir, Xcache):
    r = json.load(open(f)); z = np.load(f[:-5] + ".npz"); task, seed, mask = r["task"], r["seed"], r["mask"]
    kind = "yatc" if "yatc" in r else "cnn"
    g = r[kind]["gt"]; fields = g["fields"]; cand = g["candidates"]; ci = [fields.index(c) for c in cand]
    S = g["summary"]; E = np.array([S[c]["excess"] for c in cand]); SE = np.array([S[c].get("excess_se", 0.0) for c in cand])
    used = np.array([g["labels"][c] != "unused" for c in cand])
    d, Xall, Mall = load_inputs(kind, task, mask, r.get("win", 80), cache_dir, Xcache)
    gi = z["gt_index"]; maps = z["maps_gt"]
    same = bool(gi.max() < len(Mall) and (Mall[gi] == maps).all())
    if kind == "yatc":
        tr, te, _ = pcapio.flow_split(d["y"], d["fids"], seed)
    else:
        tr, te, _ = pcapio.flow_split_v3(d["y"], d["fids"], seed)
    sd = Xall[tr].std(0)
    rng = np.random.default_rng(seed)
    cs = change_size(Xall, Mall, gi, fields, rng) if same else None
    cnt = np.stack([(maps == FM.RID[x]).sum(1) for x in fields], 1).astype(float)
    L_eq = np.array([cnt[cnt[:, j] > 0, j].mean() if (cnt[:, j] > 0).any() else 0.0 for j in range(len(fields))])[ci]
    sc = {("length", "-"): cnt.mean(0)[ci]}
    for rule in ("mean", "sum"):
        sc[("spread", rule)] = pool(np.repeat(sd[None], len(maps), 0), maps, fields, rule)[ci]
        if cs is not None:
            sc[("change size", rule)] = pool(cs, maps, fields, rule)[ci]
    pre = "byte::" if kind == "yatc" else "cnn_byte::"
    byte = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith(pre)}
    byte["Saliency x spread"] = byte["Saliency"] * sd[None]
    pad = maps[:len(byte["Saliency"])] == FM.RID["pad"]
    pad_share = {e: float(np.abs(B)[pad[:len(B)]].sum() / max(np.abs(B).sum(), 1e-12)) for e, B in byte.items()}
    pad_share["bytes"] = float(pad.mean())
    for rule in RULES:
        for e, B in byte.items():
            sc[(e, rule)] = pool(B, maps, fields, rule)[ci]
    occ = [k for k in z.files if k.startswith("cnn_attr::Occlusion")]
    if occ:
        sc[("Occlusion", "-")] = np.atleast_2d(z[occ[0]]).mean(0)[ci]
    res = {"task": task, "seed": seed, "same_sample": same, "n_cand": len(cand), "n_unused": int((~used).sum()),
           "acc": r[kind].get("test_acc"), "model": kind, "pad_share": pad_share, "scores": {}}
    for k, s in sc.items():
        m = metrics(s, used, E, L_eq)
        for c in CUTS:
            u = (E > 3 * SE) & (E > c * E.max())
            m[f"auroc@{c}"] = auroc(u, np.asarray(s, float)) if 0 < u.sum() < len(u) else np.nan
        res["scores"][f"{k[0]}|{k[1]}"] = m
    for c in CUTS:
        u = (E > 3 * SE) & (E > c * E.max()); res[f"n_used@{c}"] = int(u.sum())
    if os.environ.get("R8_DUMP"):  # round 11: keep the field scores, to score them against other references
        res["candidates"] = list(cand)
        res["field_scores"] = {f"{k[0]}|{k[1]}": [float(x) for x in np.asarray(s, float)] for k, s in sc.items()}
    return res


def pooled(d):
    by = defaultdict(list)
    for t, v in d.items():
        if v == v:
            by[SOURCE[t]].append(v)
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")


def summarize(runs):
    tasks = sorted({x["task"] for x in runs}, key=list(SOURCE).index)
    keys = list(runs[0]["scores"])
    T = lambda k, q: {t: float(np.nanmean([x["scores"][k][q] for x in runs if x["task"] == t and k in x["scores"]])) for t in tasks}
    out = {"tasks": tasks, "runs": {t: sum(x["task"] == t for x in runs) for t in tasks},
           "same_sample": {t: all(x["same_sample"] for x in runs if x["task"] == t) for t in tasks},
           "n_unused": {t: float(np.mean([x["n_unused"] for x in runs if x["task"] == t])) for t in tasks},
           "pad_share": {t: {e: float(np.mean([x["pad_share"][e] for x in runs if x["task"] == t]))
                             for e in runs[0]["pad_share"]} for t in tasks}, "scores": {}}
    ctrl = [("length|-", "length"), ("change size|sum", "change size"), ("change size|mean", "change size (mean)"), ("spread|sum", "spread")]
    for k in keys:
        o = {}
        for q in ["auroc", "fc", "rho", "top1"] + [f"auroc@{c}" for c in CUTS]:
            per = T(k, q); o[q] = pooled(per); o[q + "_task"] = per
        pr = np.sum([x["scores"][k]["pairs"] for x in runs if k in x["scores"]], 0)
        o["pairs_pooled_count"] = [float(pr[0]), int(pr[1])]
        o["pairs_source_mean"] = pooled({t: (lambda a: a[0] / a[1] if a[1] else np.nan)(np.sum([x["scores"][k]["pairs"] for x in runs if x["task"] == t], 0)) for t in tasks})
        for ck, cn in ctrl:
            if ck in keys and ck != k:
                o[f"beats {cn}"] = int(sum(o["auroc_task"][t] > T(ck, "auroc")[t] + 1e-9 for t in tasks))
                for c in CUTS:
                    a, b = T(k, f"auroc@{c}"), T(ck, f"auroc@{c}")
                    o[f"beats {cn}@{c}"] = int(sum(a[t] > b[t] + 1e-9 for t in tasks if a[t] == a[t] and b[t] == b[t]))
                rr = [x["scores"][k]["rho"] - x["scores"][ck]["rho"] for x in runs if ck in x["scores"]]
                o[f"rho above {cn}"] = [int(sum(v > 0 for v in rr if v == v)), len(rr)]
        out["scores"][k] = o
    return out


def main():
    out, pat = sys.argv[1], sys.argv[2]
    cache = sys.argv[3] if len(sys.argv) > 3 else os.environ.get("CACHE", "realdata_v2/cache")
    runs, Xc = [], {}
    files = sorted(glob.glob(pat, recursive=True))
    seen = set(); files = [f for f in files if not (os.path.basename(f) in seen or seen.add(os.path.basename(f)))]
    files.sort(key=lambda f: (json.load(open(f))["task"], f))
    for f in files:
        try:
            x = run_one(f, cache, Xc); runs.append(x)
            print(os.path.basename(f), "same sample" if x["same_sample"] else "SAMPLE DIFFERS", flush=True)
        except FileNotFoundError as e:
            print(os.path.basename(f), "skipped:", e, flush=True)
    S = summarize(runs)
    json.dump({"runs": runs, "summary": S}, open(out + ".json", "w"), indent=1, default=float)
    L = [f"# Round 8 controls: {S['runs']} (same sample: {S['same_sample']}; unused candidates per run: {S['n_unused']})", "",
         "| scorer | AUROC | FC | rho | top-1 | pairs (source mean; count) | >length | >change size | rho > change size | AUROC@2/5/10/20% | >change size @2/5/10/20% |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, o in S["scores"].items():
        cut = " / ".join(f"{o[f'auroc@{c}']:.2f}" for c in CUTS)
        bc = " / ".join(str(o.get(f"beats change size@{c}", "-")) for c in CUTS)
        pc = o["pairs_pooled_count"]
        L.append(f"| {k} | {o['auroc']:.3f} | {o['fc']:.2f} | {o['rho']:.2f} | {o['top1']:.2f} | {o['pairs_source_mean']:.2f}; {pc[0] / max(pc[1], 1):.2f} of {pc[1]} | "
                 f"{o.get('beats length', '-')} | {o.get('beats change size', '-')} | {o.get('rho above change size', '-')} | {cut} | {bc} |")
    open(out + ".md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
