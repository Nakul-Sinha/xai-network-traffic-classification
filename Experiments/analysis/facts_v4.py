"""Print a compact facts sheet for writing the round-4 results text. Usage: python facts_v4.py RESULTS_DIR"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np
R = sys.argv[1]; ST = os.path.join(R, "stats")
r4 = json.load(open(os.path.join(ST, "r4.json")))
T, REF, SRC = r4["tasks"], r4["ref"], r4["sources"]
SOURCE = {"iscx2": "ISCX VPN", "iscx_vpn_apps": "ISCX VPN", "iscx_nonvpn_apps": "ISCX non-VPN",
          "ustc2": "USTC", "ustc_malware": "USTC", "ustc_all": "USTC", "vnat_apps": "VNAT"}
f2 = lambda x: "nan" if x is None or x != x else f"{x:.2f}"
def ms(d):
    by = defaultdict(list)
    for t, v in d.items():
        if v == v: by[SOURCE[t]].append(v)
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")
def mt(d):
    v = [x for x in d.values() if x == x]; return float(np.mean(v)) if v else float("nan")
tasks = sorted(T["ip|cnn|Saliency|fc@0.2"])
print("TASKS", tasks)
# accuracy and used counts per model
acc = defaultdict(lambda: defaultdict(list)); used = defaultdict(lambda: defaultdict(list)); cand = defaultdict(lambda: defaultdict(list))
vn = {}
for f in sorted(glob.glob(os.path.join(R, "real", "real_v4_*_seed*.json"))):
    r = json.load(open(f))
    for fam in ("cnn", "rf", "xgb"):
        if fam in r:
            acc[(r["mask"], fam)][r["task"]].append(r[fam]["test_acc"])
            g = r[fam]["gt"]; c = g["candidates"]
            used[(r["mask"], fam)][r["task"]].append(sum(g["labels"][x] != "unused" for x in c)); cand[(r["mask"], fam)][r["task"]].append(len(c))
    if r["seed"] == 0 and r["mask"] == "ip" and isinstance(r.get("data"), dict):
        lf = {c: v.get("largest_flow_share") for c, v in r["data"].items() if isinstance(v, dict)}
        if lf:
            c = max(lf, key=lambda k: lf[k] or 0)
            print("LARGEST FLOW SHARE", r["task"], c, lf[c], "| classes", len(lf),
                  "| packets", sum(v.get("sampled", 0) for v in r["data"].values() if isinstance(v, dict)),
                  "| flows", sum(v.get("flows", 0) for v in r["data"].values() if isinstance(v, dict)))
    if r["task"] == "vnat_apps" and r["seed"] == 0 and r["mask"] == "ip":
        vn = {"classes": r["classes"], "split": r["split"], "n_train": r["n_train"], "n_test": r["n_test"], "data": r.get("data")}
for k in sorted(acc):
    a = {t: np.mean(v) for t, v in acc[k].items()}; u = {t: np.mean(v) for t, v in used[k].items()}; c = {t: np.mean(v) for t, v in cand[k].items()}
    print("ACC", k, {t: f2(v) for t, v in a.items()}, "range", f2(min(a.values())), f2(max(a.values())))
    print("USED", k, {t: f"{u[t]:.1f}/{c[t]:.1f}" for t in u}, "src-mean", f"{ms(u):.1f}/{ms(c):.1f}")
if vn:
    print("VNAT classes", vn["classes"], "n_train", vn["n_train"], "n_test", vn["n_test"])
    print("VNAT split", vn["split"]); print("VNAT data", str(vn["data"])[:600])
# CNN explainers
for mask in ("ip", "none"):
    for fam in ("cnn", "rf", "xgb"):
        exs = sorted({k.split("|")[2] for k in T if k.startswith(f"{mask}|{fam}|")})
        if not exs: continue
        ch = T[f"{mask}|{fam}|{exs[0]}|chance@0.2"]
        print(f"\n== {mask} {fam}: chance per task", {t: f2(v) for t, v in ch.items()}, "src-mean", f2(ms(ch)), "task-mean", f2(mt(ch)))
        for ex in exs:
            fc, au, rc = (T[f"{mask}|{fam}|{ex}|{m}"] for m in ("fc@0.2", "auroc@0.2", "recall@0.2"))
            below = [t for t in fc if fc[t] < ch[t] - 1e-9]; above = [t for t in fc if fc[t] > ch[t] + 1e-9]
            print(f"{ex:28s} FC {f2(ms(fc))} (task {f2(mt(fc))}) below {len(below)}/{len(fc)} above {above} | rec {f2(ms(rc))} | AUROC {f2(ms(au))} "
                  f"| fc5 {f2(ms(T.get(f'{mask}|{fam}|{ex}|fc@0.05', {})))} rec5 {f2(ms(T.get(f'{mask}|{fam}|{ex}|recall@0.05', {})))} "
                  f"| AUROCnf {f2(ms(T.get(f'{mask}|{fam}|{ex}|auroc_noflags', {})))} rho {f2(ms(T.get(f'{mask}|{fam}|{ex}|rho', {})))}")
            print("      FC/AU per task", {t: f"{f2(fc[t])}/{f2(au.get(t))}" for t in fc}, "rec", {t: f2(rc[t]) for t in rc})
print("\nSOURCES (ip cnn) FC/chance/AUROC/recall")
for ex in ("Saliency", "SmoothGrad", "IntegratedGradients", "IG, data baseline", "DeepSHAP", "KernelSHAP", "Oracle (reference excess)"):
    g = lambda m: SRC.get(f"ip|cnn|{ex}|{m}", {})
    print(f"{ex:28s}", {s: f"{f2(g('fc@0.2')[s])}/{f2(g('chance@0.2')[s])}/{f2(g('auroc@0.2')[s])}/{f2(g('recall@0.2')[s])}" for s in g("fc@0.2")})
print("\nREFS (ip cnn, src-mean): n_used / chance / FC / AUROC / recall")
for rn in ("accuracy", "single floor", "matched", "accuracy (all fields)", "single floor (all fields)"):
    for ex in ("Saliency", "SmoothGrad", "IntegratedGradients", "IG, data baseline", "DeepSHAP", "KernelSHAP", "Occlusion (zero field)", "LIME", "Grad x Input"):
        g = lambda m: ms(REF.get(f"ip|cnn|{rn}|{ex}|{m}", {}))
        print(f"  {rn:26s} {ex:24s} used {g('n_used'):.1f} chance {f2(g('chance'))} FC {f2(g('fc'))} AUROC {f2(g('auroc'))} rec {f2(g('recall'))}")
print("\nTRAIN"); 
for k, v in sorted(r4["train"].items()):
    be = [x["best_epoch"] for x in v]; er = [x["epochs_run"] for x in v]
    print(" ", k, "best", be, "run", er, "acc", [round(x["acc"], 3) for x in v])
for name in ("contrasts_by_source.json", "scope.json", "oracle_other.json", "refop_necessary.json"):
    p = os.path.join(ST, name)
    if os.path.exists(p):
        d = json.load(open(p)); print("\n" + name)
        for k, v in d.items():
            print(" ", k, json.dumps(v, default=str)[:260])
# training-length check: fixed 20 epochs (round 3) against early stopping (round 4), same tasks, seeds and explainers
p = os.path.join(ST, "r4_fixed20.json")
if os.path.exists(p):
    old = json.load(open(p))["tasks"]
    print("\nFIXED-20 vs EARLY-STOPPING (ip cnn): AUROC sal / IG-data / IG-zero, FC sal / IG-data, chance; per task")
    for t in tasks:
        g = lambda D, ex, m: D.get(f"ip|cnn|{ex}|{m}", {}).get(t, float("nan"))
        row = []
        for D in (old, T):
            row.append(f"{f2(g(D,'Saliency','auroc@0.2'))}/{f2(g(D,'IG, data baseline','auroc@0.2'))}/{f2(g(D,'IntegratedGradients','auroc@0.2'))} "
                       f"FC {f2(g(D,'Saliency','fc@0.2'))}/{f2(g(D,'IG, data baseline','fc@0.2'))} ch {f2(g(D,'Saliency','chance@0.2'))}")
        print(f"  {t:18s} 20ep: {row[0]} | ES: {row[1]}")
