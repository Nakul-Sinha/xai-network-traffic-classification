"""Round 11: further checks (no new model runs).

  refop   Spearman correlation of every scorer with the reference rebuilt by each of the six operators
          (runs with --refop: seeds 0-2), from the field scores dumped by r8_controls.py (R8_DUMP=1), and the
          runs in which a scorer beats every model-free control; top field rank under each reference.
  itc     ITC-Net-blend-60: rank of the most-used field per run under the sum and |signed sum|; the ordering
          result on the packets of the 12 applications that the dataset's authors recorded normally (the four
          they list as recorded differently, Facebook Lite, Spotify, Twitter and YouTube, left out); the share of
          server-side packets (TCP source port 443) with IP TTL 63 per application.

Usage (from the Experiments folder):
  python analysis/r11_checks.py OUT.json ITC_DIR DUMP_JSON [DUMP_JSON ...]
DUMP_JSON: outputs of r8_controls.py with R8_DUMP=1 (older tasks: kernel packetdo-v11-refop; ITC: local run).
The references rebuilt by every operator are read from the run files named in each dumped run
(real_v4_* for the six ISCX/USTC tasks, real_v5_* for VNAT and ITC), searched in REFOP_DIRS (colon-separated).
"""
import glob, json, os, pickle, sys
from collections import defaultdict
import numpy as np
from scipy.stats import spearmanr
sys.path.insert(0, os.getcwd())
from realdata_v2 import fieldmap as FM, pcapio

OPS = ["packetdo", "cond_group", "cond_knn", "mean_fix", "zero_fix", "zero_mask"]
CTRL = ["length|-", "change size|sum", "change size|mean", "spread|sum", "spread|mean"]
DB = ["IG, data baseline", "DeepSHAP", "KernelSHAP"]
SHOW = CTRL + [f"{e}|{r}" for e in DB for r in ("mean", "sum", "signed_sum")] + \
       ["Saliency|mean", "Saliency|sum", "Saliency x spread|mean", "Saliency x spread|sum"]
SOURCE = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN", "ustc2": "USTC",
          "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT", "itc_apps": "ITC-Net"}
LISTED = ("facebooklite", "spotify", "twitter", "youtube")


def rho(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    return float(spearmanr(a, b).statistic) if np.ptp(a) > 0 and np.ptp(b) > 0 else float("nan")


def find_refop(task, seed, dirs):
    for d in dirs:
        for tag in ("real_v5", "real_v4"):
            p = os.path.join(d, f"{tag}_{task}_ip_seed{seed}.json")
            if os.path.exists(p):
                r = json.load(open(p))
                if "refop" in r:
                    return p, r
    return None, None


def refop_part(dumps, dirs):
    R = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))  # scorer -> op -> task -> [rho per run]
    TOP = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    check = []
    for p in dumps:
        for run in json.load(open(p))["runs"]:
            if "field_scores" not in run:
                continue
            t, s = run["task"], run["seed"]
            f, r = find_refop(t, s, dirs)
            if r is None:
                continue
            cand = run["candidates"]; FS = run["field_scores"]
            g0 = r["refop"]["packetdo"]["cnn"]["summary"]
            for op in OPS:
                if op not in r["refop"]:
                    continue
                S = r["refop"][op]["cnn"]["summary"]
                E = np.array([S[c]["excess"] if c in S else np.nan for c in cand])
                if np.isnan(E).any():
                    continue
                for k, v in FS.items():
                    R[k][op][t].append(rho(v, E))
                    v = np.asarray(v, float); TOP[k][op][t].append(int((v > v[int(np.argmax(E))]).sum()) + 1)
            # the dumped run's own reference must be the PacketDO reference of the refop file
            own = np.array([run["scores"]["length|-"]["rho"]])
            check.append([t, s, os.path.basename(f), rho(FS["length|-"], [g0[c]["excess"] for c in cand]), float(own[0])])
    return R, TOP, check


def agg(d, itc):  # mean of source means over the tasks of one group
    q = defaultdict(list)
    for t, v in d.items():
        if (t == "itc_apps") == itc and v:
            q[SOURCE[t]].append(np.nanmean(v))
    return float(np.mean([np.mean(v) for v in q.values()])) if q else float("nan")


def above_all(R, k, op, tasks):
    n = N = 0
    for t in tasks:
        if t not in R[k][op]:
            continue
        for i, x in enumerate(R[k][op][t]):
            cs = [R[c][op][t][i] for c in CTRL if t in R[c][op] and i < len(R[c][op][t])]
            N += 1; n += int(all(x > c for c in cs))
    return n, N


def pool_fields(B, maps, cand, rule):
    return FM.regions_to_fields(B, maps[:len(B)], cand, rule).mean(0)


def itc_part(D):
    P = pickle.load(open(os.path.join(D, "itc_apps_v3.pkl"), "rb")); y = np.asarray(P["y"]); names = P["names"]
    listed = [names.index(a) for a in LISTED]
    win = FM.windows(P["raws"], 80, "ip"); Mall = np.stack([FM.region_map(x, 80) for x in P["raws"]])
    out = {"top_rank": defaultdict(list), "subset": defaultdict(lambda: defaultdict(list)), "subset_top": defaultdict(list)}
    for f in sorted(glob.glob(os.path.join(D, "real_v5_itc_apps_ip_seed*.json"))):
        r = json.load(open(f)); z = np.load(f[:-5] + ".npz"); g = r["cnn"]["gt"]; cand = g["candidates"]
        E = np.array([g["summary"][c]["excess"] for c in cand]); top = int(np.argmax(E)); maps = z["maps_gt"]
        gi = z["gt_index"]; yy = y[gi]
        assert (Mall[gi] == maps).all()
        tr, te, _ = pcapio.flow_split_v3(y, np.asarray(P["fids"]), r["seed"]); sd = win[tr].std(0)
        for e in DB + ["Saliency"]:
            B = z["cnn_byte::" + e]
            for rule in ("sum", "signed_sum", "mean"):
                v = pool_fields(B, maps, cand, rule)
                out["top_rank"][f"{e}|{rule}"].append(int((v > v[top]).sum()) + 1)
        L = np.stack([(maps == FM.RID[c]).sum(1) for c in cand], 1).astype(float)
        out["top_rank"]["length|-"].append(int((L.mean(0) > L.mean(0)[top]).sum()) + 1)
        # subset: per-packet output necessity (cnn_local_dp, averaged over the draws) minus the run's checksum control
        dp = z["cnn_local_dp"]; fl = g["fields"]; ci = [fl.index(c) for c in cand]
        ncs = np.array([g["summary"][c].get("Nout_cs", 0.0) for c in cand])
        for lab, k in (("all 16", np.ones(len(yy), bool)), ("12 recorded normally", ~np.isin(yy, listed)), ("4 listed", np.isin(yy, listed))):
            Ek = dp[k][:, ci].mean(0) - ncs
            out["subset_top"][lab].append(cand[int(np.argmax(Ek))])
            out["subset"]["length|-"][lab].append(rho(L[k].mean(0), Ek))
            for rule in ("mean", "sum"):
                out["subset"][f"spread|{rule}"][lab].append(rho(pool_fields(np.repeat(sd[None], int(k.sum()), 0), maps[k], cand, rule), Ek))
            for e in DB + ["Saliency"]:
                B = z["cnn_byte::" + e]; q = k[:len(B)]
                for rule in ("mean", "sum", "signed_sum"):
                    out["subset"][f"{e}|{rule}"][lab].append(rho(pool_fields(B[q], maps[:len(B)][q], cand, rule), Ek))
        if r["seed"] == 0:
            out["local_dp_check"] = [[c, round(float(dp[:, fl.index(c)].mean()), 4), round(g["summary"][c]["Nout"], 4)] for c in cand]
    # TTL of server-side packets (TCP source port 443)
    ttl = {}
    for c, a in enumerate(names):
        n63 = n = 0
        for i in np.where(y == c)[0]:
            b = P["raws"][i]
            if len(b) < 24 or b[0] >> 4 != 4 or b[9] != 6:
                continue
            ihl = (b[0] & 15) * 4
            if len(b) < ihl + 4:
                continue
            if int.from_bytes(bytes(b[ihl:ihl + 2]), "big") == 443:
                n += 1; n63 += int(b[8] == 63)
        ttl[a] = [n63, n]
    out["ttl63_server"] = ttl
    lst = [ttl[a] for a in LISTED]; oth = [v for a, v in ttl.items() if a not in LISTED]
    out["ttl63_share"] = {"listed": sum(x[0] for x in lst) / max(sum(x[1] for x in lst), 1),
                          "others": sum(x[0] for x in oth) / max(sum(x[1] for x in oth), 1)}
    return out


def main():
    out_json, D = sys.argv[1], sys.argv[2]; dumps = sys.argv[3:]
    dirs = os.environ.get("REFOP_DIRS", D).split(":")
    R, TOP, check = refop_part(dumps, dirs)
    older = [t for t in SOURCE if t != "itc_apps"]
    res = {"refop_check": check, "refop": {}, "itc": None}
    for k in SHOW:
        if k not in R:
            continue
        res["refop"][k] = {op: {"older": agg(R[k][op], False), "itc": agg(R[k][op], True),
                                "above_all_older": above_all(R, k, op, older), "above_all_itc": above_all(R, k, op, ["itc_apps"]),
                                "first_or_second_older": sum(x <= 2 for t in older for x in TOP[k][op].get(t, [])),
                                "first_or_second_itc": sum(x <= 2 for x in TOP[k][op].get("itc_apps", [])),
                                "runs_older": sum(len(R[k][op].get(t, [])) for t in older), "runs_itc": len(R[k][op].get("itc_apps", [])),
                                "tasks_older": sorted(t for t in older if R[k][op].get(t))} for op in OPS}
    if os.path.exists(os.path.join(D, "itc_apps_v3.pkl")):
        it = itc_part(D)
        res["itc"] = {"top_rank": dict(it["top_rank"]),
                      "top_rank_summary": {k: {"first": sum(x == 1 for x in v), "first_or_second": sum(x <= 2 for x in v), "worst": max(v), "runs": len(v)}
                                           for k, v in it["top_rank"].items()},
                      "subset": {k: {lab: float(np.nanmean(v)) for lab, v in d.items()} for k, d in it["subset"].items()},
                      "subset_top": dict(it["subset_top"]), "local_dp_check": it.get("local_dp_check"),
                      "ttl63_server": it["ttl63_server"], "ttl63_share": it["ttl63_share"]}
    json.dump(res, open(out_json, "w"), indent=1)
    print("check (task, seed, file, rho of length vs refop PacketDO excess, rho of length in the dumped run):")
    for c in check:
        print("  ", c)
    print(f"{'scorer':28s} " + " ".join(f"{op:>11s}" for op in OPS) + "   (older / ITC)")
    for k, v in res["refop"].items():
        print(f"{k:28s} " + " ".join(f"{v[op]['older']:.2f}/{v[op]['itc']:.2f}" for op in OPS))
    for op in OPS:
        print(op, "above every control (older / ITC):", {k: (v[op]["above_all_older"], v[op]["above_all_itc"]) for k, v in res["refop"].items() if k not in CTRL})
    if res["itc"]:
        print(json.dumps({k: res["itc"][k] for k in ("top_rank_summary", "subset", "subset_top", "ttl63_share", "local_dp_check")}, indent=0))


if __name__ == "__main__":
    main()
