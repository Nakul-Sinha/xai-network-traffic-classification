"""Offline round-3 rescoring of the round-2 ET-BERT NATIVE runs that are not rerun (iscx2, ustc2,
ustc_malware; 3 and 10 epochs). In the native variant every visible field is TCP (tcp.seq onward), so
the old floor (largest response among the stripped fields: the ports, which reach the model only through
the TCP checksum) is the TCP checksum path floor that the matched control would give each visible
field. Labels are therefore kept; scoring is restricted to visible fields that the intervention
changed (Nout > 0 stands in for change_rate > 0, which round 2 did not record).
usage: python rescore_etbert_native.py OUT.json DIR [DIR ...]
"""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, "/home/user/v2/Experiments")
from benchmark import explainers_v2 as EX2

out, dirs = sys.argv[1], sys.argv[2:]
res = {}
for d in dirs:
    for f in sorted(glob.glob(os.path.join(d, "etbert_v2_*_native_seed*.json"))):
        r = json.load(open(f))
        if r["task"] == "iscx_vpn_apps":
            continue  # rerun in round 3 (one-flow classes)
        z = np.load(f.replace(".json", ".npz"))
        gt = r["etbert"]["gt"]
        # native input strips the IP header and the ports (24 bytes): these eight fields are invisible
        inv = {"ip.tos", "ip.id", "ip.flags", "ip.ttl", "ip.src", "ip.dst", "tcp.sport", "tcp.dport"}
        gt = dict(gt, candidates=[x for x in gt["fields"] if x not in inv and gt["summary"][x]["Nout"] > 0])
        key = f"{r['task']}|e{r['epochs']}|s{r['seed']}"
        res[key] = {"task": r["task"], "epochs": r["epochs"], "seed": r["seed"], "test_acc": r["test_acc"],
                    "floor_field": r["null_field"],
                    "candidates": gt["candidates"],
                    "used": [x for x in gt["candidates"] if gt["labels"][x] != "unused"],
                    "audit": {k.split("::", 1)[1]: EX2.audit_v3(z[k], gt) for k in z.files if k.startswith("attr::")},
                    "audit_old": {k: {"fc": v["fc_v2_unused"]} for k, v in r["etbert"]["audit"].items()}}
json.dump(res, open(out, "w"), indent=1)
for k, v in res.items():
    print(k, f"acc={v['test_acc']:.2f}", "used=", v["used"], " | ".join(
        f"{m}: FC {a['fc']:.2f} (old {v['audit_old'][m]['fc']:.2f}) ch {a['chance']:.2f} rec {a['recall']:.2f} AUROC {a['auroc']:.2f}"
        for m, a in v["audit"].items()))
