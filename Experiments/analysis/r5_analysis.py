"""Round-5 analysis: how bytes are combined into fields.

For every CNN run the field audit is recomputed under five byte-to-field rules (mean, sum, max, L2,
|signed sum|; fieldmap.regions_to_fields) from the saved byte attributions. Runs saved before round 5
(field means only) give the mean and the exact sum (mean x byte count) and nothing else. Field
occlusion is field-level and the same under every rule; tree explainers are feature-level and are
scored once.

Besides false confidence (FC), recall, chance and AUROC (naming cut 20%, candidates only) it reports
  oracle        effect-proportional explainer (importance = max(excess, 0)); recall relative to it
  top1          share of runs whose top-ranked candidate is the candidate with the largest excess
  auroc_nopay   AUROC with the payload removed from the candidates
  pairs_eq      concordance on pairs (used, unused) of candidates of the same byte length
  length        a "length explainer" (score = bytes of the field in the window) and the same with
                the explainer's field scores shuffled across fields and multiplied by length
  references    accuracy reference, matched output reference, and the matched reference cut to the
                accuracy reference's number of used fields (equal-count control)

Usage (from the Experiments folder):
  python analysis/r5_analysis.py OUT_PREFIX --cnn 'GLOB[,GLOB]' --trees 'GLOB[,GLOB]'
"""
import argparse, glob, json, os, sys
from collections import defaultdict
import numpy as np
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.getcwd())
from benchmark import explainers_v2 as EX2
from realdata_v2 import fieldmap as FM

RULES = FM.AGGREGATIONS
SOURCE = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN",
          "ustc2": "USTC", "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT"}
TASKS = ["iscx2", "iscx_vpn_apps", "iscx_nonvpn_apps", "ustc2", "ustc_malware", "ustc_all", "vnat_apps"]
SOURCES = ["ISCX VPN", "ISCX non-VPN", "USTC", "VNAT"]
ORACLE = "Oracle (effect-proportional)"
CUTS = (0.05, 0.20)


def files(globs):
    out = []
    for g in globs.split(","):
        out += sorted(glob.glob(g))
    return [f for f in out if f.endswith(".json")]


def cnn_field_attrs(r, z):
    """{rule: {explainer: (n, F) field scores}} for the CNN of one run."""
    fields = r["cnn"]["gt"]["fields"]
    maps = z["maps_gt"]
    byte = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith("cnn_byte::")}
    stored = {k.split("::", 1)[1]: np.atleast_2d(z[k]) for k in z.files if k.startswith("cnn_attr::")}
    occ = {k: v for k, v in stored.items() if k.startswith("Occlusion")}
    if byte:
        out = {}
        for rule in RULES:
            out[rule] = {k: FM.regions_to_fields(v, maps[:len(v)], fields, rule) for k, v in byte.items()}
            out[rule].update(occ)
        return out
    cnt = np.stack([(maps == FM.RID[f]).sum(1) for f in fields], 1)
    return {"mean": stored,
            "sum": {k: (v if k.startswith("Occlusion") else v * np.maximum(cnt[:len(v)], 1)) for k, v in stored.items()}}


def field_lengths(z, fields):
    """Bytes of each field in the window, averaged over the packets that carry it (0 if none do)."""
    maps = z["maps_gt"]
    cnt = np.stack([(maps == FM.RID[f]).sum(1) for f in fields], 1).astype(float)
    return np.array([cnt[cnt[:, j] > 0, j].mean() if (cnt[:, j] > 0).any() else 0.0 for j in range(len(fields))])


def extra_scores(A, gt, lengths):
    """Metrics beyond audit_v3 for one explainer (global scores = mean over packets)."""
    fields, cand = gt["fields"], gt["candidates"]
    ci = [fields.index(c) for c in cand]
    g = np.atleast_2d(A).mean(0)[ci]
    used = np.array([gt["labels"][c] != "unused" for c in cand])
    exc = np.array([gt["summary"][c].get("excess", 0.0) for c in cand])
    L = lengths[ci]
    out = {"top1": float(np.argmax(g) == np.argmax(exc))}
    keep = [i for i, c in enumerate(cand) if c != "payload"]
    u2 = used[keep]
    out["auroc_nopay"] = float(roc_auc_score(u2, g[keep])) if 0 < u2.sum() < len(u2) else np.nan
    conc, n = 0.0, 0
    for i in np.where(used)[0]:
        for j in np.where(~used)[0]:
            if abs(L[i] - L[j]) < 0.5:
                conc += 1.0 if g[i] > g[j] else (0.5 if g[i] == g[j] else 0.0); n += 1
    out["pairs_eq"] = conc / n if n else np.nan
    out["n_pairs_eq"] = n
    return out


def length_scores(gt, lengths, rng):
    fields, cand = gt["fields"], gt["candidates"]
    ci = [fields.index(c) for c in cand]
    used = np.array([gt["labels"][c] != "unused" for c in cand])
    if not 0 < used.sum() < len(used):
        return np.nan
    return float(roc_auc_score(used, lengths[ci]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--cnn", required=True)
    ap.add_argument("--trees", default="")
    a = ap.parse_args()
    rng = np.random.default_rng(0)
    R = defaultdict(lambda: defaultdict(list))     # (mask, fam, rule, ex, metric) -> task -> values
    REF = defaultdict(lambda: defaultdict(list))   # (rule, ref, ex, metric) -> task -> values (CNN, masked)
    META = defaultdict(lambda: defaultdict(list))  # (mask, what) -> task -> values
    for f in files(a.cnn):
        r = json.load(open(f))
        if "cnn" not in r:
            continue
        task, mask = r["task"], r["mask"]
        z = np.load(f[:-5] + ".npz")
        g = r["cnn"]["gt"]; fields = g["fields"]; cand = g["candidates"]
        gt = {"fields": fields, "labels": g["labels"], "candidates": cand, "summary": g["summary"]}
        lengths = field_lengths(z, fields)
        META[(mask, "gt_reused")][task].append(float(bool(r.get("cnn_gt_reused"))))
        META[(mask, "test_acc")][task].append(r["cnn"]["test_acc"])
        META[(mask, "n_used")][task].append(sum(g["labels"][c] != "unused" for c in cand))
        META[(mask, "n_cand")][task].append(len(cand))
        META[(mask, "length_auroc")][task].append(length_scores(gt, lengths, rng))
        exc_all = np.array([max(g["summary"][x].get("excess", 0.0), 0.0) for x in fields])
        orc = {c: EX2.audit_v3(exc_all, gt, named_frac=c)["recall"] for c in CUTS}
        by_rule = cnn_field_attrs(r, z)
        by_rule_o = {rule: dict(d, **{ORACLE: exc_all}) for rule, d in by_rule.items()}
        # references (masked only): accuracy, matched output, matched output cut to the accuracy count
        acc_lab = {x: ("necessary" if g["summary"][x]["Nacc"] > 0.05 else "unused") for x in fields}
        k_acc = sum(acc_lab[c] != "unused" for c in cand)
        top = sorted(cand, key=lambda c: -g["summary"][c].get("excess", 0.0))[:k_acc]
        eq_lab = {x: ("necessary" if x in top else "unused") for x in fields}
        refs = {"accuracy": acc_lab, "matched": g["labels"], "matched, equal count": eq_lab}
        for rule, attrs in by_rule_o.items():
            for ex, A in attrs.items():
                for c in CUTS:
                    au = EX2.audit_v3(A, gt, named_frac=c)
                    for m in ("fc", "recall", "auroc", "chance", "n_named", "prec_at_k"):
                        R[(mask, "cnn", rule, ex, f"{m}@{c:g}")][task].append(au.get(m, np.nan))
                    R[(mask, "cnn", rule, ex, f"relrec@{c:g}")][task].append(
                        au["recall"] / orc[c] if orc[c] and orc[c] > 0 else np.nan)
                R[(mask, "cnn", rule, ex, "rho")][task].append(EX2.audit_v3(A, gt)["rho_excess"])
                for m, v in extra_scores(A, gt, lengths).items():
                    R[(mask, "cnn", rule, ex, m)][task].append(v)
                if ex != ORACLE:  # length control: this explainer's field scores shuffled, times length
                    gg = np.atleast_2d(A).mean(0)
                    vals = []
                    for _ in range(20):
                        perm = gg.copy(); ci = [fields.index(cc) for cc in cand]
                        perm[ci] = rng.permutation(perm[ci])
                        vals.append(length_scores(gt, perm * lengths, rng))
                    R[(mask, "cnn", rule, ex, "shuffled_x_length")][task].append(float(np.nanmean(vals)))
                if mask == "ip" and ex != ORACLE:
                    for rn, lab in refs.items():
                        au = EX2.audit_v3(A, gt, named_frac=0.2, labels=lab)
                        for m in ("fc", "auroc", "chance", "n_used", "recall"):
                            REF[(rule, rn, ex, m)][task].append(au.get(m, np.nan))
    for f in files(a.trees) if a.trees else []:
        r = json.load(open(f)); task, mask = r["task"], r["mask"]
        z = np.load(f[:-5] + ".npz")
        for fam in ("rf", "xgb"):
            if fam not in r:
                continue
            g = r[fam]["gt"]; fields = g["fields"]
            gt = {"fields": fields, "labels": g["labels"], "candidates": g["candidates"], "summary": g["summary"]}
            lengths = field_lengths(z, fields)
            attrs = {k.split("::", 1)[1]: z[k] for k in z.files if k.startswith(f"{fam}_attr::")}
            exc_all = np.array([max(g["summary"][x].get("excess", 0.0), 0.0) for x in fields])
            attrs[ORACLE] = exc_all
            orc = EX2.audit_v3(exc_all, gt)["recall"]
            for ex, A in attrs.items():
                au = EX2.audit_v3(A, gt)
                for m in ("fc", "recall", "auroc", "chance", "n_named", "prec_at_k"):
                    R[(mask, fam, "feature", ex, f"{m}@0.2")][task].append(au.get(m, np.nan))
                R[(mask, fam, "feature", ex, "relrec@0.2")][task].append(au["recall"] / orc if orc else np.nan)
                for m, v in extra_scores(A, gt, lengths).items():
                    R[(mask, fam, "feature", ex, m)][task].append(v)
            META[(mask, f"{fam}_test_acc")][task].append(r[fam]["test_acc"])

    tm = lambda bt: {t: float(np.nanmean(v)) if np.isfinite(v).any() else float("nan") for t, v in bt.items()}

    def sm(tmeans):
        by = defaultdict(list)
        for t, v in tmeans.items():
            if np.isfinite(v):
                by[SOURCE[t]].append(v)
        return {s: float(np.mean(v)) for s, v in by.items()}
    S = {"tasks": {"|".join(k): tm(v) for k, v in R.items()},
         "ref": {"|".join(k): tm(v) for k, v in REF.items()},
         "meta": {"|".join(k): tm(v) for k, v in META.items()},
         "n_runs": {"|".join(k): {t: len(v) for t, v in bt.items()} for k, bt in R.items() if k[-1] == "fc@0.2"}}
    S["sources"] = {k: sm(v) for k, v in S["tasks"].items()}
    S["ref_sources"] = {k: sm(v) for k, v in S["ref"].items()}
    S["meta_sources"] = {k: sm(v) for k, v in S["meta"].items()}
    S["pooled"] = {k: float(np.mean(list(v.values()))) if v else float("nan") for k, v in S["sources"].items()}
    S["ref_pooled"] = {k: float(np.mean(list(v.values()))) if v else float("nan") for k, v in S["ref_sources"].items()}
    S["meta_pooled"] = {k: float(np.mean(list(v.values()))) if v else float("nan") for k, v in S["meta_sources"].items()}
    json.dump(S, open(a.out + ".json", "w"), indent=1)

    # ---- markdown summary
    P = S["pooled"]
    L = ["# Round-5 aggregation study (mean of source means; naming cut 20%)", ""]
    for mask in ("ip", "none"):
        rules = [ru for ru in RULES if any(k.startswith(f"{mask}|cnn|{ru}|") for k in P)]
        if not rules:
            continue
        exs = sorted({k.split("|")[3] for k in P if k.startswith(f"{mask}|cnn|{rules[0]}|")})
        L += [f"## CNN, mask={mask}: FC / chance / AUROC / recall by rule", "",
              "| explainer | " + " | ".join(rules) + " |", "|---" * (len(rules) + 1) + "|"]
        for ex in exs:
            cells = []
            for ru in rules:
                q = lambda m: P.get(f"{mask}|cnn|{ru}|{ex}|{m}", np.nan)
                cells.append(f"{q('fc@0.2'):.2f} / {q('chance@0.2'):.2f} / {q('auroc@0.2'):.2f} / {q('recall@0.2'):.2f}")
            L.append(f"| {ex} | " + " | ".join(cells) + " |")
        L += ["", f"### mask={mask}: tasks with FC below chance, top-1 rate, AUROC without payload, equal-length pairs", "",
              "| explainer | " + " | ".join(rules) + " |", "|---" * (len(rules) + 1) + "|"]
        for ex in exs:
            cells = []
            for ru in rules:
                fc = S["tasks"].get(f"{mask}|cnn|{ru}|{ex}|fc@0.2", {}); ch = S["tasks"].get(f"{mask}|cnn|{ru}|{ex}|chance@0.2", {})
                below = sum(fc[t] < ch[t] - 1e-9 for t in fc)
                q = lambda m: P.get(f"{mask}|cnn|{ru}|{ex}|{m}", np.nan)
                cells.append(f"{below}/{len(fc)} / {q('top1'):.2f} / {q('auroc_nopay'):.2f} / {q('pairs_eq'):.2f}")
            L.append(f"| {ex} | " + " | ".join(cells) + " |")
        L += ["", f"length explainer AUROC ({mask}): {S['meta_pooled'].get(f'{mask}|length_auroc', np.nan):.2f}; "
              f"reference reused from round 4 in {S['meta_pooled'].get(f'{mask}|gt_reused', np.nan):.2f} of runs", ""]
    L += ["## References (CNN, masked): FC / AUROC; gap = Saliency - IG, data baseline (AUROC)", ""]
    for ru in [ru for ru in RULES if any(k.startswith(f"{ru}|") for k in S["ref_pooled"])]:
        for rn in ("accuracy", "matched", "matched, equal count"):
            q = lambda ex, m: S["ref_pooled"].get(f"{ru}|{rn}|{ex}|{m}", np.nan)
            L.append(f"- {ru}, {rn}: used {q('Saliency', 'n_used'):.1f}, chance {q('Saliency', 'chance'):.2f}, "
                     f"saliency {q('Saliency', 'fc'):.2f}/{q('Saliency', 'auroc'):.2f}, IG-data "
                     f"{q('IG, data baseline', 'fc'):.2f}/{q('IG, data baseline', 'auroc'):.2f}, gap "
                     f"{q('Saliency', 'auroc') - q('IG, data baseline', 'auroc'):+.2f}")
    for fam in ("rf", "xgb"):
        exs = sorted({k.split("|")[3] for k in P if k.startswith(f"ip|{fam}|feature|")})
        if exs:
            L += ["", f"## {fam.upper()} (masked): FC / chance / AUROC / recall", ""]
            for ex in exs:
                q = lambda m: P.get(f"ip|{fam}|feature|{ex}|{m}", np.nan)
                L.append(f"- {ex}: {q('fc@0.2'):.2f} / {q('chance@0.2'):.2f} / {q('auroc@0.2'):.2f} / {q('recall@0.2'):.2f}")
    open(a.out + ".md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
