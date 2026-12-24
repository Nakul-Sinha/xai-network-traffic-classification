"""
Re-derive version-2 labels and audits from saved results with a different null-control set, without
rerunning any intervention. Needs each result's JSON and its .npz (attributions and per-packet responses).

  python analysis_v2/relabel.py <in_dir> <out_dir>

Real-packet runs with masked addresses use {ip.src, ip.dst} as nulls; ET-BERT native runs use every
field stripped from its input; header_masked ET-BERT runs use {ip.src, ip.dst}.
"""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from benchmark import groundtruth_v2 as GT2, explainers_v2 as EX2

STRIPPED = ["ip.tos", "ip.id", "ip.flags", "ip.ttl", "ip.src", "ip.dst", "tcp.sport", "tcp.dport"]


def nulls_for(rec, name):
    if name.startswith("real_v2_"):
        return ["ip.src", "ip.dst"] if rec["mask"] == "ip" else None
    if name.startswith("etbert_v2_"):
        return STRIPPED if rec["variant"] == "native" else ["ip.src", "ip.dst"]
    return None


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    for jp in sorted(glob.glob(os.path.join(src, "*.json"))):
        name = os.path.basename(jp)
        if not (name.startswith("real_v2_") or name.startswith("etbert_v2_")):
            continue
        rec = json.load(open(jp))
        z = np.load(jp.replace(".json", ".npz"))
        nulls = nulls_for(rec, name)
        fams = ["etbert"] if name.startswith("etbert_v2_") else [f for f in ("cnn", "rf", "xgb") if f in rec]
        for fam in fams:
            gt = rec[fam]["gt"]
            labels, cut = GT2.label_fields(gt["summary"], gt["pairs"], gt["R_sets"], nulls)
            gt["labels"], gt["cutoffs"], gt["null_fields"] = labels, cut, nulls
            pre = "" if fam == "etbert" else f"{fam}_"
            g = dict(gt, local_dp=z[f"{pre}local_dp"] if fam != "etbert" else z["local_dp"])
            keys = [k for k in z.files if k.startswith(f"{pre}attr::")] if fam != "etbert" else \
                   [k for k in z.files if k.startswith("attr::")]
            rec[fam]["audit"] = {k.split("::", 1)[1]: EX2.audit_v2(z[k], g) for k in keys}
        rec["relabelled_with_nulls"] = nulls
        json.dump(rec, open(os.path.join(dst, name), "w"), indent=1)
    print("relabelled ->", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
