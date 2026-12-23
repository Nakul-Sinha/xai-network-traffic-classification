"""Round 7: the TCP timestamp option across recordings and recording days.

Round 6 (ts_v6.py) split "across captures" by alternating capture files. This
does not separate recordings: several ISCX captures come in pairs recorded at the same time (for example
vpn_facebook_chat1a/1b), the alternating split put the two files of a pair on opposite sides, and its flow
split treated one connection seen in two files as two flows. This script

  * builds each task's sample like the main loader (pcapio.load_classes): a flow is a bidirectional 5-tuple
    merged across the files of one class, at most cap/20 packets per flow;
  * reads the wall-clock time of the packets of every capture file and groups the files of a class into
    RECORDINGS (files whose time spans overlap are one recording) and into recording DAYS (UTC date);
  * flow split: pcapio.flow_split_v3 on the merged flows, five seeds;
  * recording split and day split: for the classes with at least two units, every assignment of the units
    to training and test (half of a class's units to each side; at most 32 assignments, drawn at random
    without repetition when there are more), test on the held-out units; the same classes are also scored
    with the flow split, so that the class set is like for like;
  * reports balanced accuracy (mean recall over classes, chance 1/k), accuracy and balanced accuracy on
    the test packets that carry the option, for the inputs of ts_v6 (presence, option, header,
    header_option, header_no_ts).

Usage: DATA_ROOTS=... python realdata_v2/ts_v7.py --tasks iscx_vpn_apps,iscx_nonvpn_apps,iscx_vpn_nonvpn,iscx2 --out FILE.json
"""
import argparse, datetime as dt, itertools, json, math, os, sys
import numpy as np
from scapy.utils import RawPcapReader
from sklearn.ensemble import RandomForestClassifier
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from realdata_v2 import pcapio
from realdata_v2 import run_real_v2 as R
from realdata_v2.ts_v6 import inputs, task_spec

KEYS = ("presence", "option", "header", "header_option", "header_no_ts")
MAX_SCAN = 400_000


def file_span(path, max_scan=MAX_SCAN):
    """First and last packet time (seconds) among the first max_scan records of a capture."""
    t0 = t1 = None
    with RawPcapReader(path) as rd:
        for i in range(max_scan):
            try:
                _, m = next(rd)
            except (StopIteration, Exception):  # end of file, or the cut end of a partial download
                break
            t = getattr(m, "sec", None)
            t = ((m.tshigh << 32) | m.tslow) / (m.tsresol or 1e6) if t is None else t + m.usec / 1e6
            t0 = t if t0 is None else min(t0, t); t1 = t if t1 is None else max(t1, t)
    return t0, t1


def scan_file_safe(path, max_scan=MAX_SCAN):
    """pcapio.scan_file, but stops at a truncated record (partial downloads of very large captures)."""
    pk, keys = [], []
    with RawPcapReader(path) as rd:
        default_lt = getattr(rd, "linktype", None)
        for i in range(max_scan):
            try:
                data, meta = next(rd)
            except (StopIteration, Exception):
                break
            lt = getattr(meta, "linktype", None)
            lt = default_lt if lt is None else lt
            ip = pcapio._ip_from_frame(data, lt)
            if ip is not None:
                pk.append(ip); keys.append(pcapio.flow_key(ip))
    return pk, keys


def load(task, idx, seed=0):
    """Sample like pcapio.load_classes (merged flows), keeping each packet's capture file."""
    t = task_spec(task, idx)
    rng = np.random.default_rng(seed)
    raws, ys, fids, files_of, names, flow_ids = [], [], [], [], [], {}
    for nm, files in t["classes"].items():
        pool, keys, fidx = [], [], []
        for j, fn in enumerate(files):
            p = idx.get(fn)
            if p is None:
                raise FileNotFoundError(f"{task}/{nm}: {fn}")
            pk, kk = scan_file_safe(p, MAX_SCAN)
            pool += pk; keys += list(kk); fidx += [j] * len(pk)
        cap, per, take = t["cap"], {}, []
        for i in rng.permutation(len(pool)):
            if len(take) >= cap:
                break
            if per.get(keys[i], 0) >= max(1, cap // 20):
                continue
            per[keys[i]] = per.get(keys[i], 0) + 1; take.append(i)
        if len(take) < 200 or len(per) < 10:
            print(f"[{task}] drop {nm}: {len(take)} packets, {len(per)} flows", flush=True)
            continue
        c = len(names); names.append(nm)
        for i in sorted(take):
            raws.append(pool[i]); ys.append(c); files_of.append(files[fidx[i]])
            fids.append(flow_ids.setdefault((c, keys[i]), len(flow_ids)))
    return raws, np.array(ys), np.array(fids), np.array(files_of), names


def units(files_of, y, spans):
    """Per packet: recording id and day id (strings), with recordings = overlapping files within a class."""
    rec = np.empty(len(y), dtype=object); day = np.empty(len(y), dtype=object); info = {}
    for c in np.unique(y):
        fs = sorted(set(files_of[y == c]), key=lambda f: spans[f][0])
        groups = []
        for f in fs:  # files sorted by start time; join a group if the span overlaps the group's span
            if groups and spans[f][0] <= groups[-1][1]:
                groups[-1][0].append(f); groups[-1][1] = max(groups[-1][1], spans[f][1])
            else:
                groups.append([[f], spans[f][1]])
        for g, (gf, _) in enumerate(groups):
            for f in gf:
                m = (files_of == f) & (y == c)
                rec[m] = f"{c}:r{g}"
                day[m] = f"{c}:" + dt.datetime.utcfromtimestamp(spans[f][0]).strftime("%m-%d")
        info[int(c)] = {"recordings": [gf for gf, _ in groups],
                        "days": sorted({dt.datetime.utcfromtimestamp(spans[f][0]).strftime("%m-%d") for f in fs})}
    return rec, day, info


def score(X, y, tr, te, has, seed):
    out = {}
    yt = y[te]; cls = np.unique(yt)
    for k in KEYS:
        pr = RandomForestClassifier(n_estimators=200, max_depth=12, n_jobs=4, random_state=seed).fit(X[k][tr], y[tr]).predict(X[k][te])
        ok = pr == yt
        out[k] = float(np.mean([ok[yt == c].mean() for c in cls]))
        out[k + "_acc"] = float(ok.mean())
        h = has[te]; ch = [c for c in cls if (h & (yt == c)).any()]
        out[k + "@option"] = float(np.mean([ok[h & (yt == c)].mean() for c in ch])) if ch else float("nan")
    out["chance"] = 1.0 / len(cls)
    out["majority"] = float(np.bincount(yt).max() / len(yt))
    out["n_test"] = int(len(te)); out["n_train"] = int(len(tr)); out["option_share_test"] = float(has[te].mean())
    return out


def assignments(unit, y, classes, rng, max_n=32):
    """Every (or up to max_n random) assignment of each class's units to training (half) and test (rest).

    A class with an odd number of units n puts floor(n/2) or ceil(n/2) of them in training. The halves are
    enumerated only when the total number of assignments is at most max_n; otherwise they are drawn at
    random without repetition (never materialized, since a class with 40 recordings has ~1e11 halves)."""
    per_units, per_n = [], []
    for c in classes:
        us = sorted(set(unit[y == c])); k = len(us) // 2
        per_units.append(us)
        per_n.append(math.comb(len(us), k) * (1 if len(us) % 2 == 0 else 2))
    total = int(np.prod([float(n) for n in per_n]))
    if total <= max_n:
        per = []
        for us in per_units:
            k = len(us) // 2
            ks = [k] if len(us) % 2 == 0 else [k, k + 1]
            per.append([set(s) for kk in ks for s in itertools.combinations(us, kk)])
        return list(itertools.product(*per)), total
    seen, combos = set(), []
    while len(combos) < max_n:
        pick = []
        for us in per_units:
            k = len(us) // 2 + (int(rng.integers(2)) if len(us) % 2 else 0)
            pick.append(frozenset(rng.choice(us, size=k, replace=False).tolist()))
        key = tuple(pick)
        if key not in seen:
            seen.add(key); combos.append(tuple(set(p) for p in pick))
    return combos, total


def group_split(X, y, unit, has, label, res, task, min_side=50):
    classes = [c for c in np.unique(y) if len(set(unit[y == c])) >= 2]
    if len(classes) < 2:
        print(task, label, "fewer than two classes with two units", flush=True)
        return
    m = np.isin(y, classes); ym = np.searchsorted(classes, y)
    rng = np.random.default_rng(0)
    combos, total = assignments(unit, y, classes, rng)
    rs = []
    for a, tr_units in enumerate(combos):
        train_set = set().union(*tr_units)
        intr = np.array([u in train_set for u in unit])
        tr, te = np.where(m & intr)[0], np.where(m & ~intr)[0]
        if min(np.bincount(ym[tr], minlength=len(classes)).min(), np.bincount(ym[te], minlength=len(classes)).min()) < min_side:
            continue
        r = score(X, ym, tr, te, has, 0); r["train_units"] = sorted(train_set); rs.append(r)
        res[f"{task}|{label}|{a}"] = r
    print(task, label, f"{len(rs)} of {total} assignments; classes", len(classes), flush=True)
    for s in range(5):  # the same classes under the flow split
        sub = np.where(m)[0]
        tr, te, _ = pcapio.flow_split_v3(ym[sub], fid_global[sub], s)
        res[f"{task}|{label}_flow|{s}"] = score(X, ym, sub[tr], sub[te], has, s)
    res[f"{task}|{label}|classes"] = [int(c) for c in classes]


def main():
    global fid_global
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    idx = R._index_roots()
    res = json.load(open(a.out)) if os.path.exists(a.out) else {}
    spans = {}
    for task in a.tasks.split(","):
        if f"{task}|meta" in res and any(k.startswith(f"{task}|day") or k.startswith(f"{task}|recording|classes") for k in res):
            print(task, "already in", a.out, flush=True)
            continue
        raws, y, fids, files_of, names = load(task, idx)
        fid_global = fids
        for f in set(files_of):
            if f not in spans:
                spans[f] = file_span(idx[f])
        rec, day, info = units(files_of, y, spans)
        T, X = inputs(raws); has = T[:, 0] > 0
        res[f"{task}|meta"] = {"classes": names, "n": int(len(y)), "units": {names[c]: v for c, v in info.items()},
                               "option_share_by_class": {names[c]: float(has[y == c].mean()) for c in range(len(names))},
                               "spans": {f: [dt.datetime.utcfromtimestamp(s[0]).isoformat(), dt.datetime.utcfromtimestamp(s[1]).isoformat()]
                                         for f, s in spans.items() if f in set(files_of)}}
        for s in range(5):
            tr, te, _ = pcapio.flow_split_v3(y, fids, s)
            res[f"{task}|flow|{s}"] = score(X, y, tr, te, has, s)
        print(task, "flow", {k: round(np.mean([res[f'{task}|flow|{s}'][k] for s in range(5)]), 3) for k in KEYS}, flush=True)
        group_split(X, y, rec, has, "recording", res, task)
        group_split(X, y, day, has, "day", res, task)
        json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
