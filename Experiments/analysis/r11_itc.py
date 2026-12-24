"""Round 11 (from r10_itc.py): summary, main-paper table and supplementary section for the ITC-Net-blend-60 audit.

Round 11 adds the averaged (mean-pooled) rows, the runs in which a scorer beats every control, the rank of the
most-used field, the check on the 12 applications recorded normally, server-side TTLs and the time-gap rows
(from CHECKS_JSON, written by analysis/r11_checks.py).

Reads, from DIR (the downloaded outputs of the Kaggle kernels packetdo-v10-itc-a and -b):
  real_v5_itc_apps_ip_seed*.json   runs of the CNN, random forest and XGBoost (run_real_v2.py)
  r10_controls_*.json              controls and saliency x spread per CNN run (analysis/r8_controls.py)
  ts10_scen_itc.json, ts10_v7_itc.json, ts10_gap_itc.json   timestamp tests
  itc_fetch.json                   captures, TLS versions and TCP options per capture (fetch_itc_r10.py)
  itc_apps_v3.pkl                  the prep sample (classes, flows and packets per class)
Writes OUT_JSON (every number quoted in the paper), OUT_TAB (main-paper table) and OUT_SUPP (Section S24).

Usage: python analysis/r11_itc.py DIR OUT_JSON OUT_TAB OUT_SUPP CHECKS_JSON
"""
import glob, json, math, os, pickle, sys
from collections import Counter, defaultdict
import numpy as np

D, OUT_JSON, OUT_TAB, OUT_SUPP, CHECKS = sys.argv[1:6]
CK = json.load(open(CHECKS))["itc"]
NAMES = {"gmail": "Gmail", "googlemaps": "Google Maps", "googlemeet": "Google Meet", "youtube": "YouTube",
         "discord": "Discord", "outlook": "Microsoft Outlook", "onedrive": "OneDrive", "dropbox": "Dropbox",
         "linkedin": "LinkedIn", "whatsapp": "WhatsApp", "skype": "Skype", "spotify": "Spotify",
         "facebooklite": "Facebook Lite", "twitter": "Twitter", "instagram": "Instagram", "duolingo": "Duolingo"}


def f2(x):
    return "--" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.2f}"


def mean(v):
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    return float(np.mean(v)) if v else float("nan")


S = {}
runs = sorted(glob.glob(os.path.join(D, "real_v5_itc_apps_ip_seed*.json")))
R = [json.load(open(p)) for p in runs]
S["n_runs"] = len(R)
S["classes"] = R[0]["classes"] if R else []

# ---- data: TLS and TCP options per application (fetch), sample per class (prep) ----
fetch = json.load(open(os.path.join(D, "itc_fetch.json")))
app = defaultdict(lambda: Counter())
for j in fetch["jobs"]:
    for c in j["captures"]:
        st = c.get("stats") or {}
        a = app[j["app"]]
        a["captures"] += 1; a["truncated"] += int(c.get("truncated", False))
        for k in ("pk", "ipv4", "tcp", "udp", "udp443", "tcp443", "tcp_ts", "ch", "ch13", "sh", "sh13", "sh12"):
            a[k] += st.get(k, 0) or 0
    app[j["app"]]["scen_" + j["scenario"]] += len(j["captures"])
tot = Counter()
for a in app.values():
    tot.update(a)
S["fetch"] = {"archives": len(fetch["jobs"]), "errors": [j for j in fetch["jobs"] if j.get("err")],
              "captures": tot["captures"], "truncated": tot["truncated"], "seconds": fetch.get("seconds")}
S["tls"] = {"sh": tot["sh"], "sh13": tot["sh13"], "sh13_share": tot["sh13"] / max(tot["sh"], 1),
            "ch13_share": tot["ch13"] / max(tot["ch"], 1), "tcp_ts_share": tot["tcp_ts"] / max(tot["tcp"], 1),
            "udp443_share_ipv4": tot["udp443"] / max(tot["ipv4"], 1), "tcp443_share_tcp": tot["tcp443"] / max(tot["tcp"], 1),
            "by_app": {k: {"sh13_share": v["sh13"] / max(v["sh"], 1), "sh": v["sh"], "tcp_ts_share": v["tcp_ts"] / max(v["tcp"], 1),
                           "udp443_share": v["udp443"] / max(v["ipv4"], 1), "captures": v["captures"],
                           "scenarios": {s: v["scen_" + s] for s in "ABCDE"}} for k, v in app.items()}}
pk = os.path.join(D, "itc_apps_v3.pkl")
if os.path.exists(pk):
    P = pickle.load(open(pk, "rb"))
    y, fids = np.asarray(P["y"]), np.asarray(P["fids"])
    S["sample"] = {"packets": int(len(y)), "flows": int(len(np.unique(fids))), "classes": P["names"],
                   "by_class": {P["names"][c]: {"packets": int((y == c).sum()), "flows": int(len(np.unique(fids[y == c])))}
                                for c in range(len(P["names"]))},
                   "dropped": [k for k, v in P["stats"].items() if v.get("dropped")]}

# ---- models: accuracy, used fields, timestamp, top field ----
M = {}
for m in ("cnn", "rf", "xgb"):
    rows = [r for r in R if m in r]
    acc = [r[m]["test_acc"] for r in rows]
    nc = [len(r[m]["gt"]["candidates"]) for r in rows]
    nu = [sum(r[m]["gt"]["labels"][f] != "unused" for f in r[m]["gt"]["candidates"]) for r in rows]
    top = Counter(); ts_used = 0; ts_top = 0; ts_cand = 0
    for r in rows:
        g = r[m]["gt"]; cand = g["candidates"]
        ex = {f: g["summary"][f]["excess"] for f in cand}
        t = max(ex, key=ex.get); top[t] += 1
        if "tcp.ts" in cand:
            ts_cand += 1; ts_used += int(g["labels"]["tcp.ts"] != "unused"); ts_top += int(t == "tcp.ts")
    M[m] = {"acc": mean(acc), "acc_min": min(acc) if acc else None, "acc_max": max(acc) if acc else None,
            "cand": mean(nc), "used": mean(nu), "chance": mean([1 - u / c for u, c in zip(nu, nc)]),
            "top_field": dict(top), "ts_cand_runs": ts_cand, "ts_used_runs": ts_used, "ts_top_runs": ts_top, "runs": len(rows)}
    if m != "cnn":
        M[m]["explainers"] = {}
        for e in rows[0][m]["audit"] if rows else []:
            au = [r[m]["audit"][e] for r in rows]
            M[m]["explainers"][e] = {"fc": mean([a["fc"] for a in au]), "auroc": mean([a["auroc"] for a in au]),
                                     "rho": mean([a.get("rho_excess") for a in au]), "recall": mean([a["recall"] for a in au]),
                                     "below_chance": sum(a["fc"] < a["chance"] for a in au)}
S["models"] = M

# ---- CNN controls and explainers (r8_controls) ----
C = []
for p in sorted(glob.glob(os.path.join(D, "r10_controls_*.json"))):
    C += [r for r in json.load(open(p))["runs"] if r["task"] == "itc_apps"]
seen = set(); CR = []
for r in C:
    if r["seed"] not in seen:
        seen.add(r["seed"]); CR.append(r)
S["controls_runs"] = len(CR)
CTRL = ("length|-", "change size|sum", "change size|mean", "spread|sum", "spread|mean")
SCORERS = [("Length (control)", "length|-"), ("Change size, sum (control)", "change size|sum"),
           ("Change size, mean (control)", "change size|mean"), ("Spread, sum (control)", "spread|sum"),
           ("Spread, mean (control)", "spread|mean"), ("Saliency, mean", "Saliency|mean"), ("Saliency, sum", "Saliency|sum"),
           ("Saliency $\\times$ spread, mean", "Saliency x spread|mean"), ("Saliency $\\times$ spread, sum", "Saliency x spread|sum"),
           ("IG (zero baseline), sum", "IntegratedGradients|sum"), ("LIME, sum", "LIME|sum"), ("Occlusion", "Occlusion|-"),
           ("IG (data baseline), sum", "IG, data baseline|sum"), ("DeepSHAP, sum", "DeepSHAP|sum"), ("KernelSHAP, sum", "KernelSHAP|sum"),
           ("IG (data baseline), $|\\Sigma|$", "IG, data baseline|signed_sum"), ("DeepSHAP, $|\\Sigma|$", "DeepSHAP|signed_sum"),
           ("KernelSHAP, $|\\Sigma|$", "KernelSHAP|signed_sum"),
           ("IG (data baseline), mean", "IG, data baseline|mean"), ("DeepSHAP, mean", "DeepSHAP|mean"), ("KernelSHAP, mean", "KernelSHAP|mean")]
BREAK_AFTER = ("spread|mean", "Occlusion|-", "KernelSHAP|sum", "KernelSHAP|signed_sum")
CS = {}
for lab, key in SCORERS:
    v = [r["scores"].get(key) for r in CR if key in r["scores"]]
    if not v:
        continue
    pairs_ok = sum(x["pairs"][0] for x in v); pairs_n = sum(x["pairs"][1] for x in v)
    CS[key] = {"label": lab, "auroc": mean([x["auroc"] for x in v]), "fc": mean([x["fc"] for x in v]),
               "rho": mean([x["rho"] for x in v]), "top1": mean([x["top1"] for x in v]),
               "pairs": pairs_ok / pairs_n if pairs_n else float("nan"), "pairs_n": pairs_n,
               "auroc@0.2": mean([x.get("auroc@0.2") for x in v]), "runs": len(v)}
for key in CS:
    if key in ("length|-", "change size|sum"):
        continue
    for ctl in ("length|-", "change size|sum"):
        CS[key]["rho>" + ctl] = sum(r["scores"][key]["rho"] > r["scores"][ctl]["rho"] for r in CR if key in r["scores"])
    CS[key]["rho>all_controls"] = sum(all(r["scores"][key]["rho"] > r["scores"][c]["rho"] for c in CTRL if c != key)
                                      for r in CR if key in r["scores"])
# rank of the most-used field (from the saved byte scores): analysis/r11_checks.py
S["top_rank"] = CK["top_rank_summary"]; S["subset"] = CK["subset"]; S["ttl63"] = CK["ttl63_share"]
S["cnn_scorers"] = CS
S["cnn_unused"] = mean([r["n_unused"] for r in CR]); S["cnn_cand"] = mean([r["n_cand"] for r in CR])

# ---- timestamp ----
T = {}
p = os.path.join(D, "ts10_scen_itc.json")
if os.path.exists(p):
    J = json.load(open(p)); T["meta"] = J.get("itc_apps|meta")
    fl = [J[f"itc_apps|flow|{s}"] for s in range(5) if f"itc_apps|flow|{s}" in J]
    T["flow"] = {k: mean([f[k] for f in fl]) for k in ("presence", "option", "header", "header_option", "header_no_ts", "option@option", "chance")}
    sc = {h: J[f"itc_apps|scenario|{h}"] for h in "ABCDE" if f"itc_apps|scenario|{h}" in J}
    scf = {h: J[f"itc_apps|scenario_flow|{h}"] for h in "ABCDE" if f"itc_apps|scenario_flow|{h}" in J}
    T["scenario"] = {h: {k: v[k] for k in ("presence", "option", "header", "header_option", "header_no_ts", "option@option", "chance")}
                     | {"n_classes": len(v["classes"])} for h, v in sc.items()}
    T["scenario_flow"] = {h: {k: v[k] for k in ("option", "header", "header_no_ts", "option@option")} for h, v in scf.items()}
    T["scenario_mean"] = {k: mean([v[k] for v in sc.values()]) for k in ("presence", "option", "header", "header_option", "header_no_ts", "option@option", "chance")}
    T["scenario_flow_mean"] = {k: mean([v[k] for v in scf.values()]) for k in ("option", "header", "header_no_ts", "option@option")}
    T["header_no_ts_beats_option"] = sum(v["header_no_ts"] > v["option"] for v in sc.values())
p = os.path.join(D, "ts10_v7_itc.json")
if os.path.exists(p):
    J = json.load(open(p))
    for lab in ("recording", "day"):
        rs = [v for k, v in J.items() if k.startswith(f"itc_apps|{lab}|") and isinstance(v, dict) and "option" in v]
        fl = [v for k, v in J.items() if k.startswith(f"itc_apps|{lab}_flow|")]
        if rs:
            T[lab] = {k: mean([r[k] for r in rs]) for k in ("option", "header", "header_no_ts", "option@option", "chance")} | {"n": len(rs)}
            T[lab + "_flow"] = {k: mean([r[k] for r in fl]) for k in ("option", "header", "header_no_ts", "option@option")}
p = os.path.join(D, "ts10_gap_itc.json")
if os.path.exists(p):
    J = json.load(open(p)).get("itc_apps", {})
    T["gap"] = {"bins": J.get("bins"), "assignments_used": J.get("assignments_used"), "balanced": J.get("balanced")}
S["ts"] = T
json.dump(S, open(OUT_JSON, "w"), indent=1, default=float)

# ---- main-paper table ----
L = [r"\begin{table}[tbp]", r"\centering\footnotesize\setlength{\tabcolsep}{3pt}",
     r"\caption{ITC-Net-blend-60 (16 Android applications, 2021; %s of the ServerHellos negotiate TLS 1.3), address-masked byte CNN, %d runs. AUROC for used against unused candidates, Spearman $\rho$ with the excess, top-1 (share of runs in which the scorer's first candidate has the largest excess), equal-length (used, unused) pairs ordered correctly (%d pairs) and $\rho>$all (runs in which $\rho$ is higher than that of every control). Controls ignore the model. False confidence is 0.00 for every scorer (chance %s). The last three rows average the byte scores within a field.}" % (
         f"{100 * S['tls']['sh13_share']:.0f}\\%", len(CR), CS.get("length|-", {}).get("pairs_n", 0), f2(M["cnn"]["chance"])),
     r"\label{tab:itc}", r"\begin{adjustbox}{max width=\linewidth}", r"\begin{tabular}{@{}lccccc@{}}", r"\toprule",
     r"Scorer & AUROC & $\rho$ & top-1 & pairs & $\rho>$all \\", r"\midrule"]
MAIN_SKIP = ("change size|mean", "IntegratedGradients|sum", "LIME|sum", "Occlusion|-")
for lab, key in SCORERS:
    if key not in CS or key in MAIN_SKIP:
        continue
    x = CS[key]; aa = "--" if key in CTRL else f"{x['rho>all_controls']}/{x['runs']}"
    L.append(f"{lab} & {f2(x['auroc'])} & {f2(x['rho'])} & {f2(x['top1'])} & {100 * x['pairs']:.0f}\\% & {aa} \\\\")
    if key in BREAK_AFTER and key != "Occlusion|-":
        L.append(r"\addlinespace[2pt]")
L += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}", r"\end{table}"]
open(OUT_TAB, "w").write("\n".join(L) + "\n")

# ---- supplementary section S24 ----
Q = [r"\section{ITC-Net-blend-60}", "",
     r"ITC-Net-blend-60 \cite{itcnet2024} (Mendeley Data, CC BY 4.0) holds the traffic of 60 Android applications recorded "
     r"from October to December 2021 in five scenarios (A--E) by five users with different phones (Android 6 to 11), "
     r"locations and Internet providers in Iran; a laptop captured the phone's traffic through its hotspot, and background "
     r"traffic was removed by matching the flows that PCAPdroid attributed to the application. We used the 16 applications "
     r"of international services listed in Table~\ref{tab:itcdata}, fetched by \texttt{realdata\_v2/fetch\_itc\_r10.py} "
     r"(each capture renamed \texttt{itc\_<app>\_<scenario>\_<k>.pcap}; classic pcap captures longer than 80~MB keep their "
     r"first 80~MB of whole records, %d of %d captures). TLS versions are counted on the first 30,000 packets of each capture "
     r"from the ClientHello and ServerHello \texttt{supported\_versions} extension. The task \texttt{itc\_apps} uses the same "
     r"loader, sampling rule (2,000 packets per class, at most 100 per flow), flow-grouped split, address masking, models, "
     r"explainers and controls as the other tasks." % (S["fetch"]["truncated"], S["fetch"]["captures"]), ""]
Q += [r"\begin{table}[h]\centering\footnotesize", r"\caption{ITC-Net-blend-60 applications: captures per scenario, sampled packets and flows, the share of ServerHellos that negotiate TLS 1.3, the share of TCP packets with the timestamp option, and the share of IPv4 packets on UDP port 443 (QUIC, not read by the pipeline).}",
      r"\label{tab:itcdata}", r"\begin{tabular}{lcccccrrccc}", r"\toprule",
      r"Application & A & B & C & D & E & packets & flows & TLS 1.3 & TCP ts & UDP/443 \\", r"\midrule"]
smp = S.get("sample", {}).get("by_class", {})
for k in NAMES:
    if k not in S["tls"]["by_app"]:
        continue
    a = S["tls"]["by_app"][k]; sc = a["scenarios"]; sm = smp.get(k, {})
    Q.append(f"{NAMES[k]} & " + " & ".join(str(sc[s]) for s in "ABCDE") +
             f" & {sm.get('packets', '--')} & {sm.get('flows', '--')} & {100 * a['sh13_share']:.0f}\\% & {100 * a['tcp_ts_share']:.0f}\\% & {100 * a['udp443_share']:.0f}\\% \\\\")
Q += [r"\midrule", f"All & & & & & & {S.get('sample', {}).get('packets', '--')} & {S.get('sample', {}).get('flows', '--')} & "
      f"{100 * S['tls']['sh13_share']:.0f}\\% & {100 * S['tls']['tcp_ts_share']:.0f}\\% & {100 * S['tls']['udp443_share_ipv4']:.0f}\\% \\\\",
      r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
# models
Q += [r"\paragraph{Models and reference} " + "; ".join(
    f"{m.upper() if m != 'xgb' else 'XGBoost'}: accuracy {f2(M[m]['acc'])} ({f2(M[m]['acc_min'])}--{f2(M[m]['acc_max'])}), "
    f"{M[m]['used']:.1f} of {M[m]['cand']:.1f} candidates used (chance {f2(M[m]['chance'])}), TCP timestamp used in "
    f"{M[m]['ts_used_runs']} of {M[m]['ts_cand_runs']} runs and the field with the largest effect in {M[m]['ts_top_runs']}; "
    "fields with the largest effect: " + ", ".join(f"\\texttt{{{f}}} {n}" for f, n in sorted(M[m]['top_field'].items(), key=lambda t: -t[1]))
    for m in ("cnn", "rf", "xgb") if M[m]["runs"]).replace("CNN", "CNN").replace("RF", "Random forest") + ".", ""]
for m in ("rf", "xgb"):
    if M[m]["runs"]:
        allused = M[m]["chance"] == 0
        Q.append(r"\paragraph{" + ("Random forest" if m == "rf" else "XGBoost") + " explainers} " +
                 ("The model uses every candidate in every run, so false confidence is zero by construction and AUROC is undefined (--). " if allused else "") + "; ".join(
            f"{e}: false confidence {f2(v['fc'])} (below chance in {v['below_chance']} of {M[m]['runs']} runs), AUROC {f2(v['auroc'])}, $\\rho$ {f2(v['rho'])}"
            for e, v in M[m]["explainers"].items()) + ".")
        Q.append("")
# CNN scorers full
Q += [r"\begin{table}[h]\centering\footnotesize", r"\caption{ITC-Net-blend-60, byte CNN: every scorer, with the controls of Section S22. $>$length and $>$c.s.: runs in which the scorer's Spearman correlation with the excess exceeds that of length or of the summed change size; $>$all: exceeds every control. AUROC@20\%: AUROC at the 20\% necessity cut.}",
      r"\label{tab:itcfull}", r"\begin{tabular}{lcccccccc}", r"\toprule",
      r"Scorer & AUROC & AUROC@20\% & $\rho$ & top-1 & pairs & FC & $\rho>$length / c.s. / all \\", r"\midrule"]
for lab, key in SCORERS:
    if key not in CS:
        continue
    x = CS[key]
    cmp = "--" if key in ("length|-", "change size|sum") else f"{x['rho>length|-']} / {x['rho>change size|sum']} / {x['rho>all_controls']} of {x['runs']}"
    Q.append(f"{lab} & {f2(x['auroc'])} & {f2(x['auroc@0.2'])} & {f2(x['rho'])} & {f2(x['top1'])} & {100 * x['pairs']:.0f}\\% & {f2(x['fc'])} & {cmp} \\\\")
Q += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
# timestamp
if T.get("scenario"):
    Q += [r"\begin{table}[h]\centering\footnotesize", r"\caption{ITC-Net-blend-60: random forests on the TCP timestamp option and on header fields (balanced accuracy, chance $1/k$; inputs as in Table~5 of the main paper). Flow: flows held out (five seeds). Scenario: trained on four scenarios and tested on the held-out one (different user, phone, place and provider), on the classes with at least 50 packets on both sides; in parentheses the same classes with flows held out. Option$^{a}$: the option model on the test packets that carry the option.}",
          r"\label{tab:itcts}", r"\begin{tabular}{lccccccc}", r"\toprule",
          r"Split & classes & presence & option & option$^{a}$ & header & header + opt. & header w/o ts \\", r"\midrule"]
    fl = T["flow"]
    Q.append(f"Flow & {len(S['classes'])} & {f2(fl['presence'])} & {f2(fl['option'])} & {f2(fl['option@option'])} & {f2(fl['header'])} & {f2(fl['header_option'])} & {f2(fl['header_no_ts'])} \\\\")
    for h, v in T["scenario"].items():
        w = T["scenario_flow"].get(h, {})
        Q.append(f"Held-out scenario {h} & {v['n_classes']} & {f2(v['presence'])} & {f2(v['option'])} ({f2(w.get('option'))}) & {f2(v['option@option'])} & "
                 f"{f2(v['header'])} ({f2(w.get('header'))}) & {f2(v['header_option'])} & {f2(v['header_no_ts'])} ({f2(w.get('header_no_ts'))}) \\\\")
    for lab in ("recording", "day"):
        if lab in T:
            v = T[lab]; w = T[lab + "_flow"]
            Q.append(f"{lab.capitalize()} split ({v['n']} assignments) & & & {f2(v['option'])} ({f2(w['option'])}) & {f2(v['option@option'])} & {f2(v['header'])} ({f2(w['header'])}) & & {f2(v['header_no_ts'])} ({f2(w['header_no_ts'])}) \\\\")
    Q += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
# ---- round 11: applications recorded differently, rank of the most-used field, 12 applications, time gaps ----
tt = CK["ttl63_server"]; LST = ("facebooklite", "spotify", "twitter", "youtube")
Q += [r"\paragraph{Applications recorded differently} The dataset's authors state that, because of Internet access "
      r"restrictions in Iran, the traffic of ten of their applications was recorded differently from the others "
      r"\cite{itcnet2024}; four of them are among our 16: Facebook Lite, Spotify, Twitter and YouTube. Their supplementary "
      r"material on Mendeley Data describes the recording; the article itself does not say what differed, so we describe the difference as it appears in the packets. In our sample, %.0f\%% of these four applications' packets sent from TCP "
      r"port 443 carry an IP TTL of 63, against %.0f\%% for the other twelve (%s; among the twelve, %s); the TTL is the field with the largest "
      r"effect for both tree models in every run, so part of what they learn may be this recording difference. The ordering "
      r"result does not depend on these four applications (Table~\ref{tab:itcsub})." % (
          100 * CK["ttl63_share"]["listed"], 100 * CK["ttl63_share"]["others"],
          ", ".join(f"{NAMES[a]} {100 * tt[a][0] / max(tt[a][1], 1):.0f}" + "\\%" for a in LST),
          ", ".join(f"{NAMES[a]} {100 * v[0] / v[1]:.0f}" + "\\%" + f" of {v[1]} packets" for a, v in sorted(tt.items(), key=lambda t: -t[1][0] / max(t[1][1], 1))
                    if a not in LST and v[1] and v[0] / v[1] > 0.1)), ""]
TRK = [("IG, data baseline", "IG (data baseline)"), ("DeepSHAP", "DeepSHAP"), ("KernelSHAP", "KernelSHAP"), ("Saliency", "Saliency")]
Q += [r"\begin{table}[h]\centering\footnotesize", r"\caption{ITC-Net-blend-60, byte CNN: runs (of %d) in which the field with the largest excess is ranked first, or first or second, and its worst rank, from the saved byte scores (\texttt{analysis/r11\_checks.py}). Length ranks it first or second in %d runs.}" % (
          CK["top_rank_summary"]["length|-"]["runs"], CK["top_rank_summary"]["length|-"]["first_or_second"]),
      r"\label{tab:itcrank}", r"\begin{tabular}{lccc}", r"\toprule", r"Scorer & first & first or second & worst rank \\", r"\midrule"]
for e, lab in TRK:
    for rule, rl in (("sum", "sum"), ("signed_sum", r"$|\Sigma|$"), ("mean", "mean")):
        v = CK["top_rank_summary"][f"{e}|{rule}"]
        Q.append(f"{lab}, {rl} & {v['first']} & {v['first_or_second']} & {v['worst']} \\\\")
Q += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
SUBK = [("length|-", "Length (control)"), ("spread|sum", "Spread, sum (control)"), ("spread|mean", "Spread, mean (control)")] + \
       [(f"{e}|{r}", f"{lab}, {rl}") for e, lab in TRK for r, rl in (("sum", "sum"), ("signed_sum", r"$|\Sigma|$"), ("mean", "mean"))]
Q += [r"\begin{table}[h]\centering\footnotesize", r"\caption{ITC-Net-blend-60, byte CNN: Spearman correlation with the excess computed on the evaluation packets of all 16 applications, of the 12 recorded normally, and of the four recorded differently (Facebook Lite, Spotify, Twitter, YouTube); mean of five runs. The excess on a subset is the subset's mean output necessity minus the run's checksum control. The field with the largest excess is the source port in every run on all 16 and on the 12.}",
      r"\label{tab:itcsub}", r"\begin{tabular}{lccc}", r"\toprule", r"Scorer & all 16 & 12 recorded normally & 4 recorded differently \\", r"\midrule"]
for k, lab in SUBK:
    v = CK["subset"][k]
    Q.append(f"{lab} & {f2(v['all 16'])} & {f2(v['12 recorded normally'])} & {f2(v['4 listed'])} \\\\")
Q += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
G = json.load(open(os.path.join(D, "ts10_gap_itc.json"))).get("itc_apps", {})
if G.get("bins"):
    Q += [r"\begin{table}[h]\centering\footnotesize", r"\caption{ITC-Net-blend-60: the recording split of Table~\ref{tab:itcts} by the time between a held-out recording and the nearest training recording of the same class (as Table~6 of the main paper): recall on the held-out recording's packets that carry the option, averaged over (assignment, recording) pairs with at least 20 such packets (%d assignments). Recordings 12~h or more away were made %.0f~h to %.0f days away.}" % (
              G.get("assignments_used", 0), G["bins"]["12 h or more"]["gap_h_range"][0], G["bins"]["12 h or more"]["gap_h_range"][1] / 24),
          r"\label{tab:itcgap}", r"\begin{tabular}{lccccc}", r"\toprule",
          r"Gap & recordings (pairs) & classes & option & header & header w/o ts \\", r"\midrule"]
    for b, v in G["bins"].items():
        Q.append(f"{b} & {v['recordings']} ({v['rows']}) & {len(v['classes'])} & {f2(v['option@option'])} & {f2(v['header@option'])} & {f2(v['header_no_ts@option'])} \\\\")
    Q += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
    S["ts"]["gap_bins"] = {b: {k: v[k] for k in ("recordings", "rows", "gap_h_range", "option@option", "header@option", "header_no_ts@option")} | {"classes": len(v["classes"])}
                           for b, v in G["bins"].items()}
    json.dump(S, open(OUT_JSON, "w"), indent=1, default=float)
open(OUT_SUPP, "w").write("\n".join(Q) + "\n")
print(json.dumps({"models": {m: {k: M[m][k] for k in ("acc", "used", "cand", "chance", "ts_used_runs", "ts_top_runs", "top_field")} for m in M},
                  "tls": {k: S["tls"][k] for k in ("sh13_share", "ch13_share", "tcp_ts_share", "udp443_share_ipv4")},
                  "ts": {k: T.get(k) for k in ("flow", "scenario_mean", "scenario_flow_mean", "header_no_ts_beats_option", "recording", "day")}},
                 indent=1, default=float))
