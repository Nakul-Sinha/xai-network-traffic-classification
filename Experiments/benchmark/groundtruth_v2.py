"""
Interventional ground truth, version 2.

Version 1 (groundtruth.py) scores a field by the drop in ACCURACY under one PacketDO draw.
That conflates "not necessary" with "not used": a field the model reads, but whose effect is
absorbed by the decision margin or by a substitute field, gets N close to 0 and is then counted
as unused. Version 2 measures what attribution methods actually explain, the model OUTPUT, and
labels every field as necessary, redundant or unused before any explainer is scored.

For a frozen model with class-probability function P(.) and test packets x_1..x_n:

  dp_i(F)   = | P(x_i)[c_i] - P(do(F := f ~ P_hat(F)) x_i)[c_i] |,  c_i = predicted class on x_i
  Nout(F)   = mean_i dp_i(F), averaged over `draws` independent PacketDO draws (with a standard error)
  flip(F)   = fraction of packets whose predicted class changes under do(F)
  Nacc(F)   = accuracy drop (version 1 quantity), averaged over the same draws
  Npair(F,G)= Nout({F,G}) for every pair, the smallest group-necessity probe

Field status (all relative to the null-control field, which the generator never ties to the label):
  necessary  Nout(F) exceeds the null-control response by more than `k_se` standard errors
             AND by at least `min_rel` of the largest Nout
  redundant  not necessary, but F belongs to a minimal sufficient set (R(M) search), or some pair
             {F,G} with G also not necessary has Npair(F,G) above the necessity cutoff
  unused     neither

The per-packet dp_i(F) matrix is also returned so local (per-packet) attributions can be audited.
"""
import itertools
import numpy as np

from benchmark.groundtruth import _apply, _apply_ctrl, redundancy, sufficiency, CANDIDATE_FIELDS


def output_necessity(packets, y, proba, sampler, fields=CANDIDATE_FIELDS, draws=5):
    """Nout, flip rate and Nacc per field, each averaged over `draws` PacketDO draws, with two
    matched controls per draw (round 3, checksum-path correction):

      Nout_cs   response to the checksums the intervention produces, with the field itself unchanged
      Nout_dir  response to the field's own bytes, with the original checksums kept
      excess    mean over draws of Nout - Nout_cs (paired), with its standard error

    A field reaches the model directly and through the checksums it enters (IP header fields only
    through the IP checksum, TCP fields and payload through the TCP checksum, addresses through
    both). The matched control gives every field the floor of its own checksum path.
    proba(packets) -> (n, C) array of class probabilities from the frozen model.
    Returns (acc0, summary dict, per-packet dp matrix of shape (n, len(fields))).
    """
    n = len(packets)
    P0 = proba(packets)
    c = P0.argmax(1)
    idx = np.arange(n)
    acc0 = float((c == y).mean())
    summary, local = {}, np.zeros((n, len(fields)))
    for j, fn in enumerate(fields):
        dps, dcs, dds, flips, accs, chg = [], [], [], [], [], []
        per_pkt = np.zeros(n)
        for _ in range(draws):
            full, cs, direct, changed = _apply_ctrl(packets, [fn], sampler)
            P1 = proba(full)
            d = np.abs(P0[idx, c] - P1[idx, c])
            per_pkt += d / draws
            dps.append(d.mean())
            dcs.append(np.abs(P0[idx, c] - proba(cs)[idx, c]).mean())
            dds.append(np.abs(P0[idx, c] - proba(direct)[idx, c]).mean())
            chg.append(float(changed.mean()))
            flips.append(float((P1.argmax(1) != c).mean()))
            accs.append(acc0 - float((P1.argmax(1) == y).mean()))
        local[:, j] = per_pkt
        se = (lambda v: float(np.std(v, ddof=1) / np.sqrt(draws)) if draws > 1 else 0.0)
        ex = np.array(dps) - np.array(dcs)
        summary[fn] = {
            "Nout": float(np.mean(dps)), "Nout_se": se(dps),
            "Nout_cs": float(np.mean(dcs)), "Nout_cs_se": se(dcs),
            "Nout_dir": float(np.mean(dds)), "Nout_dir_se": se(dds),
            "excess": float(ex.mean()), "excess_se": se(ex),
            "change_rate": float(np.mean(chg)),
            "flip": float(np.mean(flips)),
            "Nacc": float(np.mean(accs)), "Nacc_se": se(accs),
        }
    return acc0, summary, local


def pair_necessity(packets, proba, sampler, fields, draws=3):
    """Paired-control excess for every unordered pair of fields (the smallest group-necessity probe):
    Nout({F,G}) minus the response to the checksums the pair intervention produces."""
    n = len(packets)
    P0 = proba(packets)
    c = P0.argmax(1)
    idx = np.arange(n)
    out, raw = {}, {}
    for f, g in itertools.combinations(fields, 2):
        vals, raws = [], []
        for _ in range(draws):
            full, cs, _, _ = _apply_ctrl(packets, [f, g], sampler)
            r = np.abs(P0[idx, c] - proba(full)[idx, c]).mean()
            raws.append(r)
            vals.append(r - np.abs(P0[idx, c] - proba(cs)[idx, c]).mean())
        out[f"{f}|{g}"] = float(np.mean(vals))
        out[f"{f}|{g}|se"] = float(np.std(vals, ddof=1) / np.sqrt(draws)) if draws > 1 else 0.0
        raw[f"{f}|{g}"] = float(np.mean(raws))
    return out, raw


def label_fields(summary, pairs, r_sets, null_field, k_se=3.0, min_rel=0.05):
    """Assign necessary / redundant / unused to every field (see module docstring).

    necessary : the field's output response EXCEEDS the response to the null-control field (a pure
                noise field) by more than k_se combined standard errors and by at least min_rel of
                the largest excess. A dense byte model responds to any random byte change, so the
                null response, not zero, is the floor.
    redundant : not necessary, but in a minimal sufficient set, or super-additive with another
                non-necessary field: Npair(F,G) - (Nout(F) + Nout(G)) > min_rel * largest excess.
                Substitutes (OR-logic) show near-zero singles and a large pair; independent fields
                are at most additive.
    """
    # No null-control field (e.g. real packets with addresses visible): the floor is zero.
    # Several null-control fields (fields the model provably cannot see, whose interventions reach
    # it only through recomputed checksums): the floor is the LARGEST of their responses.
    nulls = [null_field] if isinstance(null_field, str) else list(null_field or [])
    if nulls:
        null_field = max(nulls, key=lambda f: summary[f]["Nout"])
        null = summary[null_field]
    else:
        null_field, null = None, {"Nout": 0.0, "Nout_se": 0.0}
    floor = null["Nout"]
    excess = {f: v["Nout"] - floor for f, v in summary.items()}
    emax = max(max(excess.values()), 1e-9)

    def is_necessary(f, v):
        se = np.hypot(v["Nout_se"], null["Nout_se"])
        return excess[f] > max(k_se * se, min_rel * emax)

    necessary = {f for f, v in summary.items() if f not in nulls and is_necessary(f, v)}
    in_sets = {f for s in (r_sets or []) for f in s}
    pair_cut = min_rel * emax
    redundant = set()
    for key, val in pairs.items():
        f, g = key.split("|")
        if f in necessary or g in necessary:
            continue
        if val - (summary[f]["Nout"] + summary[g]["Nout"]) > pair_cut:
            redundant |= {f, g}
    redundant |= (in_sets - necessary)
    labels = {}
    for f in summary:
        if f in necessary:
            labels[f] = "necessary"
        elif f in redundant and f not in nulls:
            labels[f] = "redundant"
        else:
            labels[f] = "unused"
    return labels, {"floor": floor, "floor_field": null_field, "pair_cutoff": pair_cut, "max_excess": emax}


def label_fields_matched(summary, pairs, r_sets, visible, k_se=3.0, min_rel=0.05, min_change=0.01):
    """Round-3 labels with a per-field, checksum-path-matched floor (replaces the global null floor).

    necessary : visible, changed by the intervention in at least `min_change` of packets, and its
                response exceeds its own checksum-only control (paired excess) by more than k_se
                standard errors and by at least min_rel of the largest excess over visible fields
    redundant : as in `label_fields` (super-additive pair of non-necessary fields, or in a minimal
                sufficient set), restricted to visible fields
    unused    otherwise. Invisible fields (masked or stripped) are unused by construction and are not
              candidates for scoring.
    """
    vis = [f for f in summary if f in set(visible)]
    excess = {f: summary[f].get("excess", 0.0) for f in vis}
    emax = max(max(excess.values()) if excess else 0.0, 1e-9)
    necessary = {f for f in vis
                 if summary[f].get("change_rate", 1.0) >= min_change
                 and excess[f] > max(k_se * summary[f].get("excess_se", 0.0), min_rel * emax)}
    cand = [f for f in vis if summary[f].get("change_rate", 1.0) >= min_change]
    pair_cut = min_rel * emax
    redundant = set()
    for key, val in (pairs or {}).items():  # pairs hold paired-control excesses (and their SEs)
        if key.endswith("|se"):
            continue
        f, g = key.split("|")
        if f not in cand or g not in cand or f in necessary or g in necessary:
            continue
        se = np.sqrt(pairs.get(key + "|se", 0.0) ** 2 + summary[f].get("excess_se", 0.0) ** 2
                     + summary[g].get("excess_se", 0.0) ** 2)
        if val - (excess[f] + excess[g]) > max(pair_cut, k_se * se):
            redundant |= {f, g}
    redundant |= ({f for s in (r_sets or []) for f in s} & set(cand)) - necessary
    labels = {f: ("necessary" if f in necessary else "redundant" if f in redundant else "unused")
              for f in summary}
    return labels, {"rule": "matched", "pair_cutoff": pair_cut, "max_excess": emax,
                    "visible": vis, "candidates": cand}


def label_fields_direct(summary, visible, k_se=3.0, min_rel=0.05, min_change=0.01):
    """Sensitivity labels: necessity of the field's own bytes with the original checksums held
    (no floor needed: an invisible field then has exactly zero response)."""
    vis = [f for f in summary if f in set(visible)]
    emax = max(max([summary[f].get("Nout_dir", 0.0) for f in vis] or [0.0]), 1e-9)
    return {f: ("necessary" if f in vis and summary[f].get("change_rate", 1.0) >= min_change
                and summary[f]["Nout_dir"] > max(k_se * summary[f].get("Nout_dir_se", 0.0), min_rel * emax)
                else "unused") for f in summary}


def ground_truth_v2(packets, y, proba, evaluate, sampler, fields=CANDIDATE_FIELDS,
                    null_field="tcp.sport", draws=5, pair_draws=3, invisible=None):
    """Everything version 2 needs for one model cell.

    Round 3: labels use the matched checksum-path floor (`label_fields_matched`) over the visible
    fields; `invisible` lists fields the model cannot see (masked addresses, stripped headers).
    Pairs, sufficiency and redundancy are searched over visible fields only. The round-2 labels with
    the global null floor are kept as `labels_legacy` for comparison.
    """
    invisible = list(invisible or [])
    visible = [f for f in fields if f not in invisible]
    acc0, summ, local = output_necessity(packets, y, proba, sampler, fields, draws)
    pairs, pairs_raw = pair_necessity(packets, proba, sampler, visible, pair_draws)
    r_sets = redundancy(packets, y, evaluate, sampler, visible)
    S = sufficiency(packets, y, evaluate, sampler, visible)
    labels, cut = label_fields_matched(summ, pairs, r_sets, visible)
    legacy, legacy_cut = label_fields(summ, pairs_raw, r_sets, null_field)
    return {"acc": acc0, "fields": list(fields), "summary": summ, "pairs": pairs, "pairs_raw": pairs_raw,
            "R_sets": r_sets, "R": len(r_sets), "S": S, "labels": labels, "cutoffs": cut,
            "candidates": cut["candidates"], "invisible": invisible,
            "labels_direct": label_fields_direct(summ, visible),
            "labels_legacy": legacy, "cutoffs_legacy": legacy_cut, "local_dp": local}
