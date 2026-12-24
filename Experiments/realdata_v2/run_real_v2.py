"""
Real-packet audit, version 2 (Phase 4 of the revision plan).

Fixes over realdata/pcap_bytelevel.py and realdata/ustc_bytelevel.py:
  - per-packet byte-to-field map that follows each packet's IHL and TCP data offset (fieldmap.py);
    the TCP timestamp is its own field, checksums and lengths are scored as dependent fields;
  - train/test split by flow, stratified by class (pcapio.flow_split), not by random packet;
  - IP addresses masked in the model input by default (--mask ip); --mask none is the ablation;
  - multi-class tasks (ISCX VPN apps, USTC-TFC malware families) next to the two binary tasks the
    paper used, and any number of seeds;
  - the version-2 ground truth (output-level necessity, repeated draws, necessary/redundant/unused
    labels) and the version-2 audit (predicted-class, local and threshold-free metrics).

Usage:
  python realdata_v2/run_real_v2.py prep --task iscx2
  python realdata_v2/run_real_v2.py run  --task iscx2 --seed 0 --mask ip --models cnn,rf
Data are found by file name under the directories in $DATA_ROOTS (colon-separated).
"""
import warnings; warnings.filterwarnings("ignore")
import argparse, json, os, pickle, sys, time
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import groundtruth as GT, groundtruth_v2 as GT2, explainers_v2 as EX2
from realdata_v2 import pcapio, fieldmap as FM, models_mc as MM
from benchmark import explainers_extra_v2 as EXX

OUT = os.environ.get("OUT", os.path.join(HERE, "results"))
CACHE = os.environ.get("CACHE", os.path.join(HERE, "cache"))

TASKS = {
    # the paper's two binary tasks, same files
    "iscx2": {"cap": 5000, "classes": {
        "facebook": ["vpn_facebook_audio2.pcap", "vpn_facebook_chat1a.pcap", "vpn_facebook_chat1b.pcap"],
        "ftps": ["vpn_ftps_A.pcap", "vpn_ftps_B.pcap"]}},
    "ustc2": {"cap": 5000, "classes": {"Miuref": ["Miuref.pcap"], "Geodo": ["Geodo.pcap"]}},
    # multi-class extensions
    "iscx_vpn_apps": {"cap": 2000, "classes": {
        "facebook": ["vpn_facebook_audio2.pcap", "vpn_facebook_chat1a.pcap", "vpn_facebook_chat1b.pcap"],
        "ftps": ["vpn_ftps_A.pcap", "vpn_ftps_B.pcap"],
        "sftp": ["vpn_sftp_A.pcap", "vpn_sftp_B.pcap"],
        "netflix": ["vpn_netflix_A.pcap"],
        "vimeo": ["vpn_vimeo_A.pcap", "vpn_vimeo_B.pcap"],
        "youtube": ["vpn_youtube_A.pcap"],
        "spotify": ["vpn_spotify_A.pcap"],
        "email": ["vpn_email2a.pcap", "vpn_email2b.pcap"],
        "bittorrent": ["vpn_bittorrent.pcap"]}},
    "ustc_malware": {"cap": 2000, "classes": {k: [f"{k}.pcap"] for k in
        ["Cridex", "Geodo", "Htbot", "Miuref", "Neris", "Nsis-ay", "Shifu", "Tinba", "Virut", "Zeus"]}},
    # all twenty USTC-TFC2016 classes (ten benign, ten malware); classes without TCP are dropped
    "ustc_all": {"cap": 1000, "classes": dict(
        **{k: [f"{k}.pcap"] for k in
           ["Cridex", "Geodo", "Htbot", "Miuref", "Neris", "Nsis-ay", "Shifu", "Tinba", "Virut", "Zeus"]},
        **{"BitTorrent": ["BitTorrent.pcap"], "Facetime": ["Facetime.pcap"], "FTP": ["FTP.pcap"],
           "Gmail": ["Gmail.pcap"], "MySQL": ["MySQL.pcap"], "Outlook": ["Outlook.pcap"],
           "Skype": ["Skype.pcap"], "SMB": ["SMB-1.pcap", "SMB-2.pcap"],
           "Weibo": ["Weibo-1.pcap", "Weibo-2.pcap", "Weibo-3.pcap", "Weibo-4.pcap"],
           "WorldOfWarcraft": ["WorldOfWarcraft.pcap"]})},
}


def _prior(task, mask, seed):
    """Earlier result for the same cell ($PRIOR), relabelled with the current null-control set."""
    d = os.environ.get("PRIOR")
    if not d:
        return None, None
    tag = os.environ.get("PRIOR_TAG")
    if tag:  # round 5: reuse the round-4 reference when the retrained model is identical; labels are final
        hits = sorted(__import__("glob").glob(os.path.join(d, "**", f"{tag}_{task}_{mask}_seed{seed}.json"), recursive=True))
        if not hits:
            return None, None
        rec, z = json.load(open(hits[0])), np.load(hits[0].replace(".json", ".npz"))
        for fam in ("cnn", "rf", "xgb"):
            if fam in rec:
                rec[fam]["gt"]["local_dp"] = z[f"{fam}_local_dp"]
                rec[fam]["gt"]["null_fields"] = ["ip.src", "ip.dst"] if mask == "ip" else None
        return rec, z
    jp = os.path.join(d, f"real_v2_{task}_{mask}_seed{seed}.json")
    if not os.path.exists(jp):
        return None, None
    rec, z = json.load(open(jp)), np.load(jp.replace(".json", ".npz"))
    null = ["ip.src", "ip.dst"] if mask == "ip" else None
    for fam in ("cnn", "rf", "xgb"):
        if fam in rec:
            g = rec[fam]["gt"]
            g["labels"], g["cutoffs"] = GT2.label_fields(g["summary"], g["pairs"], g["R_sets"], null)
            g["null_fields"] = null
            g["local_dp"] = z[f"{fam}_local_dp"]
    return rec, z


def _same(a, b):
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return a.shape == b.shape and np.allclose(a, b, rtol=1e-4, atol=1e-7)


def _index_roots():
    idx = {}
    for root in os.environ.get("DATA_ROOTS", "").split(":"):
        if not root:
            continue
        for d, _, files in os.walk(root, followlinks=True):
            for f in files:
                idx.setdefault(f, os.path.join(d, f))
    return idx


# Round 3: ISCX non-VPN application captures (the other tasks use only the VPN half). File names are
# matched by pattern because the capture set mixes .pcap and .pcapng; VPN captures are excluded, and a
# class with too few TCP flows is dropped by load_classes like any other.
# ITC-Net-blend-60 applications used in round 10 (archive name -> class name)
ITC_APPS_BY_ARCHIVE = {"Gmail": "gmail", "Google Maps": "googlemaps", "Google Meet": "googlemeet", "Youtube": "youtube",
                       "Discord": "discord", "Microsoft Outlook": "outlook", "OneDrive": "onedrive", "Dropbox": "dropbox",
                       "LinkedIn": "linkedin", "Whatsapp Messenger": "whatsapp", "Skype": "skype", "Spotify": "spotify",
                       "Facebook Lite": "facebooklite", "Twitter": "twitter", "Instagram": "instagram", "Duolingo": "duolingo"}
ITC_APPS = tuple(ITC_APPS_BY_ARCHIVE.values())
PATTERN_TASKS = {
    "iscx_nonvpn_apps": {"cap": 2000, "patterns": {
        "facebook": r"^facebook_?chat", "hangouts": r"^hangouts?_chat", "skype": r"^skype_chat",
        "email": r"^email\d", "ftps": r"^ftps_", "sftp": r"^sftp", "scp": r"^scp",
        "netflix": r"^netflix\d", "spotify": r"^spotify\d", "vimeo": r"^vimeo\d",
        "youtube": r"^youtube", "bittorrent": r"^torrent"}},
    # Round 4: VNAT (MIT Lincoln Laboratory, 2022), non-VPN captures, one class per application; an
    # independent source. Classes whose captures carry too few TCP flows are dropped by load_classes.
    "vnat_apps": {"cap": 2000, "patterns": {
        app: rf"^nonvpn_{app}" for app in
        ("ssh", "rdp", "sftp", "rsync", "scp", "netflix", "youtube", "vimeo", "skype", "voip")}},
    # Round 10: ITC-Net-blend-60 (Mendeley Data, CC BY 4.0; Android apps recorded Oct-Dec 2021 in five
    # scenarios A-E by different users, phones and networks); a source with TLS 1.3 traffic. The fetch step
    # of the Kaggle kernel renames every capture to itc_<app>_<scenario>_<k>.pcap.
    "itc_apps": {"cap": 2000, "patterns": {app: rf"^itc_{app}_[A-E]_" for app in ITC_APPS}},
}


def _resolve_patterns(task, idx):
    import re
    t = PATTERN_TASKS[task]
    classes = {}
    for nm, pat in t["patterns"].items():
        rx = re.compile(pat, re.I)
        files = sorted(f for f in idx if rx.search(f) and f.lower().endswith((".pcap", ".pcapng"))
                       and not f.lower().startswith("vpn"))
        if files:
            classes[nm] = files
    return {"cap": t["cap"], "classes": classes}


def prep(task):
    idx = _index_roots()
    if task in PATTERN_TASKS:
        TASKS[task] = _resolve_patterns(task, idx)
        print(f"[prep {task}] files by class: {TASKS[task]['classes']}")
    t = TASKS[task]
    spec, names = {}, list(t["classes"])
    for c, nm in enumerate(names):
        paths = [idx.get(f) for f in t["classes"][nm]]
        missing = [f for f, p in zip(t["classes"][nm], paths) if p is None]
        if missing:
            raise FileNotFoundError(f"{task}/{nm}: {missing} not under DATA_ROOTS")
        spec[c] = paths
    t0 = time.time()
    multi = len(names) > 2
    # round 3: one flow = one 5-tuple across the class's files; at most cap/20 packets per flow;
    # every kept class needs at least 10 flows (so at least 5 train and 2 test flows) and 200 packets
    raws, y, fids, stats = pcapio.load_classes(spec, "/", t["cap"], seed=0, min_packets=200, min_flows=10,
                                               cap_per_flow=max(1, t["cap"] // 20), merge_files=True)
    kept = [names[c] for c in spec if not stats[c].get("dropped")]
    if len(kept) < len(names) and not multi:
        raise RuntimeError(f"{task}: a class of a binary task was dropped")
    os.makedirs(CACHE, exist_ok=True)
    pickle.dump({"raws": raws, "y": y, "fids": fids, "names": kept,
                 "stats": {names[c]: s for c, s in stats.items()}},
                open(os.path.join(CACHE, f"{task}_v3.pkl"), "wb"))
    print(f"[prep {task}] {len(raws)} packets, {len(np.unique(fids))} flows, {len(kept)} classes, {time.time()-t0:.0f}s")
    for c, s in stats.items():
        print(f"   {names[c]:12s} " + ("DROPPED " if s.get("dropped") else "") +
              f"scanned={s['tcp_packets_scanned']:7d} flows={s['flows']} sampled={s.get('sampled', 0)} "
              f"flows_sampled={s.get('flows_sampled', s.get('flows_after_cap'))} largest={s.get('largest_flow_share')}")


def _stratified_head(y, idx, n, seed):
    """Up to n indices from idx, spread as evenly as possible over classes."""
    rng = np.random.default_rng(seed)
    by = {c: list(rng.permutation(idx[y[idx] == c])) for c in np.unique(y[idx])}
    out = []
    while len(out) < n and any(by.values()):
        for c in list(by):
            if by[c] and len(out) < n:
                out.append(by[c].pop())
    return np.array(out)


def _pick(sv, c, n_classes):
    sv = np.asarray(sv)
    if sv.ndim == 3 and sv.shape[-1] == n_classes:
        return sv[np.arange(len(c)), :, c]
    if sv.ndim == 3 and sv.shape[0] == n_classes:
        return sv[c, np.arange(len(c)), :]
    return sv


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items() if k != "local_dp"}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return o


REFOPS = {"packetdo": 5, "cond_group": 5, "cond_knn": 5, "mean_fix": 1, "zero_fix": 1, "zero_mask": 1}


def reference_by_operator(pk_all, pk_gt, fids, gi, fields, probas, rec, arr, invisible, seed):
    """Single-field necessity under six operators, each with its matched checksum-only control, and
    every explainer of this run scored against the resulting necessity labels (round 3).

    Same models and attributions as the main audit, so no retraining or identity check is needed.
    """
    from packetdo.operators_v2 import OperatorSet
    feat = lambda p: FM.features(bytes(p), "none")
    drop_cols = {}
    for i, nm in enumerate(FM.FEATURES):
        drop_cols.setdefault(FM.FEATURE_TO_FIELD.get(nm, nm), []).append(i)
    opset = OperatorSet(pk_all, seed=seed + 1, featurize=feat, groups=list(fids))
    grp = fids[gi]
    P0 = {m: f(pk_gt) for m, f in probas.items()}
    c0 = {m: P.argmax(1) for m, P in P0.items()}
    idx = np.arange(len(gi))
    visible = [f for f in fields if f not in invisible]
    out = {}
    for op_name, draws in REFOPS.items():
        summ = {m: {} for m in probas}
        for fn in fields:
            d, dc, ch = {m: [] for m in probas}, {m: [] for m in probas}, []
            for _ in range(draws):
                inter = opset.apply(pk_gt, [fn], op_name, group_of=grp, drop_cols=drop_cols)
                ctrl = [GT._set_chk(o.copy(), q) if q is not o else o for o, q in zip(pk_gt, inter)]
                ch.append(float(np.mean([bytes(o) != bytes(q) for o, q in zip(pk_gt, inter)])))
                for m, f in probas.items():
                    d[m].append(float(np.abs(P0[m][idx, c0[m]] - f(inter)[idx, c0[m]]).mean()))
                    dc[m].append(float(np.abs(P0[m][idx, c0[m]] - f(ctrl)[idx, c0[m]]).mean()))
            for m in probas:
                ex = np.array(d[m]) - np.array(dc[m])
                summ[m][fn] = {"Nout": float(np.mean(d[m])), "Nout_cs": float(np.mean(dc[m])),
                               "excess": float(ex.mean()),
                               "excess_se": float(ex.std(ddof=1) / np.sqrt(draws)) if draws > 1 else 0.0,
                               "change_rate": float(np.mean(ch))}
        out[op_name] = {}
        for m in probas:
            labels, cut = GT2.label_fields_matched(summ[m], {}, [], visible)
            # candidates per operator: visible and actually changed by THIS operator
            gt = {"fields": fields, "summary": summ[m], "labels": labels, "candidates": cut["candidates"]}
            attrs = {k.split("::", 1)[1]: v for k, v in arr.items() if k.startswith(f"{m}_attr::")}
            out[op_name][m] = {"summary": summ[m], "labels": labels, "candidates": cut["candidates"],
                               "audit": {k: EX2.audit_v3(a, gt) for k, a in attrs.items()}}
        print(f"  [refop {op_name}] " + " | ".join(
            f"{m}: nec={sum(l == 'necessary' for l in out[op_name][m]['labels'].values())}" for m in probas), flush=True)
    return out


def run(task, seed, mask, models, draws, gt_n, win, extra=False, refop=False):
    t0 = time.time()
    prior, prior_z = None, None  # round 3: every reference is recomputed (new splits, matched floor)
    if os.environ.get("PRIOR_TAG"):  # round 5: reuse a round-4 reference only if the model is identical
        prior, prior_z = _prior(task, mask, seed)
    d = pickle.load(open(os.path.join(CACHE, f"{task}_v3.pkl"), "rb"))
    raws, y, fids, names = d["raws"], d["y"], d["fids"], d["names"]
    C = len(names)
    tr, te, split_notes = pcapio.flow_split_v3(y, fids, seed)
    gi = _stratified_head(y, te, gt_n, seed)
    pk_all = pcapio.to_scapy(raws)  # sampler pool: all packets, class-agnostic (as in version 1)
    pk_gt = [pk_all[i] for i in gi]
    y_gt = y[gi]
    maps_gt = np.stack([FM.region_map(raws[i], win) for i in gi])
    fields = list(FM.INTERVENABLE)
    # masked addresses are invisible to the model except through the recomputed checksums
    null = ["ip.src", "ip.dst"] if mask == "ip" else None
    rec = {"task": task, "classes": names, "seed": seed, "mask": mask, "win": win, "draws": draws,
           "n_train": int(len(tr)), "n_test": int(len(te)), "n_gt": int(len(gi)),
           "split": split_notes, "data": _clean(d["stats"]), "null_field": null, "device": MM.DEVICE}
    if os.environ.get("PRIOR_TAG"):
        rec["prior_found"] = prior is not None
    arr = {"gt_index": gi, "maps_gt": maps_gt}
    PROBAS = {}
    sampler_seed = seed + 1

    def gt_for(proba):
        def evaluate(packets, yy):
            return float((proba(packets).argmax(1) == yy).mean())
        return GT2.ground_truth_v2(pk_gt, y_gt, proba, evaluate, GT.make_sampler(pk_all, seed=sampler_seed),
                                   fields, null, draws, invisible=null or [])

    def as_bytes(packets):
        return [bytes(p) for p in packets]

    if "cnn" in models:
        Xtr = FM.windows([raws[i] for i in tr], win, mask)
        Xte = FM.windows([raws[i] for i in te], win, mask)
        Xgt = FM.windows([raws[i] for i in gi], win, mask)
        if os.environ.get("CNN_FIXED_EPOCHS"):  # round-3 behaviour (fixed 20 epochs)
            cnn = MM.train_cnn(Xtr, y[tr], C, seed=seed); rec["cnn_train"] = {"rule": "fixed 20 epochs"}
        else:
            cnn, rec["cnn_train"] = MM.train_cnn_es(Xtr, y[tr], fids[tr], C, seed=seed)
            print(f"[cnn] early stop: best epoch {rec['cnn_train']['best_epoch']} of {rec['cnn_train']['epochs_run']}, "
                  f"val loss {rec['cnn_train']['best_val_loss']:.4f}", flush=True)
        test_acc = float((MM.cnn_proba(cnn, Xte).argmax(1) == y[te]).mean())
        cnn = cnn.cpu()  # attribution and ground-truth passes are small; CPU keeps runs comparable
        MM.DEVICE = "cpu"; EX2.M.DEVICE = "cpu"

        def proba_cnn(packets):
            return MM.cnn_proba(cnn, FM.windows(as_bytes(packets), win, mask))
        PROBAS["cnn"] = proba_cnn

        byte = {"Saliency": EX2.cnn_saliency_local(cnn, Xgt)}
        sal = FM.regions_to_fields(byte["Saliency"], maps_gt, fields)
        if prior is not None and "cnn" in prior and _same(sal, prior_z["cnn_attr::Saliency"]):
            gt = prior["cnn"]["gt"]; rec["cnn_gt_reused"] = True
        else:
            gt = gt_for(proba_cnn); rec["cnn_gt_reused"] = False
        c_gt = proba_cnn(pk_gt).argmax(1)
        expl = {
            "Saliency": sal,
        }
        byte["IntegratedGradients"] = EX2.cnn_ig_local(cnn, Xgt)
        expl["IntegratedGradients"] = FM.regions_to_fields(byte["IntegratedGradients"], maps_gt, fields)
        # field occlusion: zero the field's bytes in the model input (no recomputation), the
        # classic deletion baseline; a different operator from the ground truth's PacketDO
        P0 = MM.cnn_proba(cnn, Xgt)[np.arange(len(gi)), c_gt]
        occ = np.zeros((len(gi), len(fields)))
        for j, f in enumerate(fields):
            Xo = Xgt.copy(); Xo[maps_gt == FM.RID[f]] = 0.0
            occ[:, j] = np.abs(P0 - MM.cnn_proba(cnn, Xo)[np.arange(len(gi)), c_gt])
        expl["Occlusion (zero field)"] = occ
        try:
            import shap
            n = min(200, len(gi))
            e = shap.DeepExplainer(cnn, torch.tensor(Xtr[:100], dtype=torch.float32))
            sv = e.shap_values(torch.tensor(Xgt[:n], dtype=torch.float32), check_additivity=False)
            byte["DeepSHAP"] = _pick(sv, c_gt[:n], C)
            expl["DeepSHAP"] = FM.regions_to_fields(byte["DeepSHAP"], maps_gt[:n], fields)
        except Exception as ex:
            rec["deepshap_error"] = str(ex)[:200]
        # attribution mass the explainers put on dependent and masked regions (not in the field audit)
        side = {}
        for nm, fn in (("Saliency", EX2.cnn_saliency_local), ("IntegratedGradients", EX2.cnn_ig_local)):
            A = np.abs(fn(cnn, Xgt))
            tot = A.sum()
            side[nm] = {r: float(A[maps_gt == FM.RID[r]].sum() / tot) for r in FM.DEPENDENT + FM.OTHER + ["ip.src", "ip.dst"]}
        if extra:
            xx, errs = EXX.cnn_extras(cnn, Xgt, Xtr, seed=seed)
            for k, v in xx.items():
                byte[k] = v
                expl[k] = FM.regions_to_fields(v, maps_gt[:len(v)], fields)
            if errs:
                rec["cnn_extra_errors"] = errs
        rec["cnn"] = {"test_acc": test_acc, "gt": _clean(gt),
                      "audit": {k: EX2.audit_v3(v, gt) for k, v in expl.items()},
                      "audit_legacy": {k: EX2.audit_v2(v, dict(gt, labels=gt["labels_legacy"])) for k, v in expl.items()},
                      "audit_direct": {k: EX2.audit_v3(v, gt, labels=gt["labels_direct"]) for k, v in expl.items()},
                      "byte_mass": side}
        if os.environ.get("BYTE_ATTR"):  # round 5: the field audit under every byte-to-field rule
            rec["cnn"]["audit_agg"] = {
                agg: dict({k: EX2.audit_v3(FM.regions_to_fields(v, maps_gt[:len(v)], fields, agg), gt)
                           for k, v in byte.items()},
                          **{"Occlusion (zero field)": rec["cnn"]["audit"]["Occlusion (zero field)"]})
                for agg in FM.AGGREGATIONS}
            arr.update({f"cnn_byte::{k}": np.asarray(v, dtype=np.float32) for k, v in byte.items()})
            if prior is not None:
                rec["cnn_prior_saliency_match"] = bool(rec.get("cnn_gt_reused"))
        arr["cnn_local_dp"] = gt["local_dp"]
        arr.update({f"cnn_attr::{k}": v for k, v in expl.items()})
        print(f"[cnn] test_acc={test_acc:.4f} gt_acc={gt['acc']:.4f} {time.time()-t0:.0f}s", flush=True)

    for fam in [m for m in models if m in ("rf", "xgb")]:
        Ftr = FM.feature_matrix([raws[i] for i in tr], mask)
        Fte = FM.feature_matrix([raws[i] for i in te], mask)
        Fgt = FM.feature_matrix([raws[i] for i in gi], mask)
        mdl = MM.train_rf(Ftr, y[tr], seed=seed) if fam == "rf" else MM.train_xgb(Ftr, y[tr], C, seed=seed)
        test_acc = float((mdl.predict(Fte) == y[te]).mean())

        def proba_t(packets, mdl=mdl):
            return mdl.predict_proba(FM.feature_matrix(as_bytes(packets), mask))
        PROBAS[fam] = proba_t

        import shap
        n = min(200, len(gi))
        c = mdl.predict(Fgt[:n]).astype(int)
        sv_pd = shap.TreeExplainer(mdl, feature_perturbation="tree_path_dependent").shap_values(Fgt[:n], check_additivity=False)
        tsp = FM.features_to_fields(_pick(sv_pd, c, C), fields)
        if prior is not None and fam in prior and _same(tsp, prior_z[f"{fam}_attr::TreeSHAP path-dependent"]):
            gt_t = prior[fam]["gt"]; rec[f"{fam}_gt_reused"] = True
        else:
            gt_t = gt_for(proba_t); rec[f"{fam}_gt_reused"] = False
        imp = np.atleast_2d(mdl.feature_importances_)
        expl_t = {
            "Impurity (global)" if fam == "rf" else "Gain (global)": FM.features_to_fields(imp, fields)[0],
            "TreeSHAP path-dependent": tsp,
        }
        try:
            sv_iv = shap.TreeExplainer(mdl, data=Ftr[:100], feature_perturbation="interventional").shap_values(
                Fgt[:n], check_additivity=False)
            expl_t["TreeSHAP interventional"] = FM.features_to_fields(_pick(sv_iv, c, C), fields)
        except Exception as ex:
            rec[f"{fam}_interventional_error"] = str(ex)[:200]
        if extra:
            xx, errs = EXX.tree_extras(mdl, Fgt, Ftr, seed=seed)
            for k, v in xx.items():
                expl_t[k] = FM.features_to_fields(v, fields)
            if errs:
                rec[f"{fam}_extra_errors"] = errs
        rec[fam] = {"test_acc": test_acc, "gt": _clean(gt_t),
                    "audit": {k: EX2.audit_v3(v, gt_t) for k, v in expl_t.items()},
                    "audit_legacy": {k: EX2.audit_v2(v, dict(gt_t, labels=gt_t["labels_legacy"])) for k, v in expl_t.items()},
                    "audit_direct": {k: EX2.audit_v3(v, gt_t, labels=gt_t["labels_direct"]) for k, v in expl_t.items()}}
        arr[f"{fam}_local_dp"] = gt_t["local_dp"]
        arr.update({f"{fam}_attr::{k}": v for k, v in expl_t.items()})
        print(f"[{fam}] test_acc={test_acc:.4f} gt_acc={gt_t['acc']:.4f} {time.time()-t0:.0f}s", flush=True)

    if refop:
        rec["refop"] = reference_by_operator(pk_all, pk_gt, fids, gi, fields, PROBAS, rec, arr, null or [], seed)
        print(f"[refop] done {time.time()-t0:.0f}s", flush=True)
    rec["seconds"] = round(time.time() - t0, 1)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, f"{os.environ.get('RUN_TAG', 'real_v4')}_{task}_{mask}_seed{seed}.json")
    json.dump(rec, open(out, "w"), indent=1)
    np.savez_compressed(out.replace(".json", ".npz"), **arr)
    for fam in ("cnn", "rf", "xgb"):
        if fam not in rec:
            continue
        g = rec[fam]["gt"]
        print(f"[{fam}] acc={g['acc']:.4f} R={g['R']} sets={g['R_sets']}")
        print("   labels:", {f: l[0] for f, l in g["labels"].items()})
        print("   Nout:", {f: round(v['Nout'], 4) for f, v in g["summary"].items()})
        print("   excess:", {f: round(v['excess'], 4) for f, v in g["summary"].items()})
        for m, r in rec[fam]["audit"].items():
            print(f"   {m:26s} FC={r['fc']:.2f} chance={r['chance']:.2f} recall={r['recall']:.2f} "
                  f"AUROC={r['auroc']:.2f} named={r['n_named']}/{r['n_cand']} legacyFC={rec[fam]['audit_legacy'][m]['fc_v2_unused']:.2f}")
    print("seconds", rec["seconds"], "->", out)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep"); p.add_argument("--task", required=True, choices=list(TASKS) + list(PATTERN_TASKS))
    r = sub.add_parser("run")
    r.add_argument("--task", required=True, choices=list(TASKS) + list(PATTERN_TASKS))
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--mask", default="ip", choices=list(FM.MASKS))
    r.add_argument("--models", default="cnn,rf")
    r.add_argument("--draws", type=int, default=5)
    r.add_argument("--gt_n", type=int, default=800)
    r.add_argument("--win", type=int, default=80)
    r.add_argument("--refop", action="store_true", help="also rebuild single-field necessity under six operators")
    r.add_argument("--extra", action="store_true",
                   help="add Grad x Input, SmoothGrad, IG with data baseline, KernelSHAP and LIME")
    a = ap.parse_args()
    if a.cmd == "prep":
        prep(a.task)
    else:
        torch.manual_seed(a.seed)
        run(a.task, a.seed, a.mask, a.models.split(","), a.draws, a.gt_n, a.win, a.extra, a.refop)


if __name__ == "__main__":
    main()
