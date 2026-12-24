"""Round 8: the timestamp result across recordings, by the time between recordings.

The recording split of ts_v7.py reports one balanced accuracy per task. This
number averages test recordings made minutes after a training recording of the same class with recordings
made on another day. This script repeats the recording split of ts_v7 (same sample, same recordings, same
assignments, same random forest) and, for every assignment and every held-out recording with at least
MIN_OPT test packets that carry the option, records

  * the gap: the time between the held-out recording and the nearest training recording of its class
    (0 if their spans overlap), in hours, and whether the two start on the same UTC date;
  * the recall of each input (option, header, header_no_ts) on the recording's option packets and on all
    of its packets.

It then averages the rows within gap bins (under 1 h, 1 to 12 h, 12 h or more) and reports the balanced
accuracies of the split, which must equal those of ts_v7.

Usage: DATA_ROOTS=... python realdata_v2/ts_gap_r8.py --tasks iscx_vpn_apps,iscx_nonvpn_apps --out FILE.json
"""
import argparse, datetime as dt, json, os, sys
import numpy as np
from sklearn.ensemble import RandomForestClassifier
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from realdata_v2 import run_real_v2 as R
from realdata_v2 import ts_v7 as V
from realdata_v2.ts_v6 import inputs

KEYS = ("option", "header", "header_no_ts")
BINS = ((0.0, 1.0, "under 1 h"), (1.0, 12.0, "1 to 12 h"), (12.0, float("inf"), "12 h or more"))
MIN_OPT = 20


def rec_spans(rec, files_of, spans):
    out = {}
    for r in set(rec):
        fs = set(files_of[rec == r])
        out[r] = (min(spans[f][0] for f in fs), max(spans[f][1] for f in fs))
    return out


def gap_hours(a, b):
    return max(a[0] - b[1], b[0] - a[1], 0.0) / 3600.0


def day(t):
    return dt.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d")


def run_task(task, idx, spans):
    raws, y, fids, files_of, names = V.load(task, idx)
    for f in set(files_of):
        if f not in spans:
            spans[f] = V.file_span(idx[f])
    rec, _, _ = V.units(files_of, y, spans)
    T, X = inputs(raws); has = T[:, 0] > 0
    classes = [c for c in np.unique(y) if len(set(rec[y == c])) >= 2]
    if len(classes) < 2:
        return {"classes": names, "scored": [], "note": "fewer than two classes with two recordings"}
    m = np.isin(y, classes); ym = np.searchsorted(classes, y)
    rs = rec_spans(rec, files_of, spans)
    combos, total = V.assignments(rec, y, classes, np.random.default_rng(0))
    rows, bal = [], []
    for a, tr_units in enumerate(combos):
        train_set = set().union(*tr_units)
        intr = np.array([u in train_set for u in rec])
        tr, te = np.where(m & intr)[0], np.where(m & ~intr)[0]
        if min(np.bincount(ym[tr], minlength=len(classes)).min(), np.bincount(ym[te], minlength=len(classes)).min()) < 50:
            continue  # as in ts_v7.group_split
        ok = {}
        for k in KEYS:
            pr = RandomForestClassifier(n_estimators=200, max_depth=12, n_jobs=4, random_state=0).fit(X[k][tr], ym[tr]).predict(X[k][te])
            ok[k] = pr == ym[te]
        yt = ym[te]
        bal.append({k: float(np.mean([ok[k][yt == c].mean() for c in np.unique(yt)])) for k in KEYS})
        rt, ht = rec[te], has[te]
        for r in sorted(set(rt)):
            c = int(r.split(":")[0])
            own = [x for x in train_set if x.startswith(f"{c}:")]
            near = min(own, key=lambda x: gap_hours(rs[r], rs[x]))
            q = rt == r; qo = q & ht
            if qo.sum() < MIN_OPT:
                continue
            rows.append({"assignment": a, "recording": r, "class": names[c], "gap_h": gap_hours(rs[r], rs[near]),
                         "same_date": day(rs[r][0]) == day(rs[near][0]), "n_option": int(qo.sum()), "n": int(q.sum()),
                         **{k + "@option": float(ok[k][qo].mean()) for k in KEYS},
                         **{k: float(ok[k][q].mean()) for k in KEYS}})
    out = {"classes": names, "scored": [names[c] for c in classes], "assignments_used": len(bal), "assignments_total": total,
           "balanced": {k: float(np.mean([b[k] for b in bal])) for k in KEYS}, "rows": rows, "bins": {}, "per_class": {}}
    for lo, hi, lab in BINS:
        sel = [r for r in rows if lo <= r["gap_h"] < hi]
        if sel:
            out["bins"][lab] = {"rows": len(sel), "recordings": len({r["recording"] for r in sel}),
                                "classes": sorted({r["class"] for r in sel}), "same_date_rows": sum(r["same_date"] for r in sel),
                                "gap_h_range": [min(r["gap_h"] for r in sel), max(r["gap_h"] for r in sel)],
                                **{k + "@option": float(np.mean([r[k + "@option"] for r in sel])) for k in KEYS},
                                **{k: float(np.mean([r[k] for r in sel])) for k in KEYS}}
    for cn in sorted({r["class"] for r in rows}):
        sel = [r for r in rows if r["class"] == cn]
        out["per_class"][cn] = {"rows": len(sel), "gap_h_median": float(np.median([r["gap_h"] for r in sel])),
                                **{k + "@option": float(np.mean([r[k + "@option"] for r in sel])) for k in KEYS}}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    idx = R._index_roots()
    res = json.load(open(a.out)) if os.path.exists(a.out) else {}
    spans = {}
    for task in a.tasks.split(","):
        if task in res:
            print(task, "already in", a.out, flush=True)
            continue
        res[task] = run_task(task, idx, spans)
        r = res[task]
        print(task, "balanced", {k: round(v, 3) for k, v in r.get("balanced", {}).items()}, flush=True)
        for lab, b in r.get("bins", {}).items():
            print("  ", lab, b["recordings"], "recordings", b["rows"], "rows", b["classes"],
                  {k: round(b[k + "@option"], 2) for k in KEYS}, flush=True)
        json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
