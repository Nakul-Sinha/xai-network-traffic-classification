"""Round-8 kernel: model-free controls and saliency x spread for the CNN, MLP and YaTC runs; VNAT timestamp by gap."""
import base64, io, json, os, sys, tarfile
sys.path.insert(0, "/home/user/kaggle")
import make_kernel as MK
import make_r5 as R5

SRC = R5.SRC
EXTRA = ["analysis/r8_controls.py"]


def overlay_b64():
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for d in R5.KEEP_DIRS:
            for root, dirs, files in os.walk(os.path.join(SRC, d)):
                dirs[:] = [x for x in dirs if x not in ("__pycache__", "results", "results_v2", "results_v3", "cache", "data")]
                for f in files:
                    if f.endswith(".py"):
                        p = os.path.join(root, f)
                        t.add(p, arcname="./" + os.path.relpath(p, SRC))
        for f in EXTRA:
            t.add(os.path.join(SRC, f), arcname="./" + f)
    return base64.b64encode(buf.getvalue()).decode()


R5.overlay_b64 = overlay_b64
C = "/kaggle/temp/cache"
yatc_chain = ("import subprocess, sys\n"
              "for t in ['iscx2', 'iscx_vpn_apps', 'ustc2', 'ustc_malware']:\n"
              "    subprocess.run([sys.executable, 'yatc_v2/run_yatc_v2.py', 'prep', '--task', t])\n"
              f"subprocess.run([sys.executable, 'analysis/r8_controls.py', 'realdata_v2/results/r8_yatc', '/kaggle/input/**/yatc_v5_*_ip_seed*.json', '{C}'])\n")
cells = [
    ("ts8_gap_vnat", ["realdata_v2/ts_gap_r8.py", "--tasks", "vnat_apps", "--out", "realdata_v2/results/ts8_gap_vnat.json"]),
    ("r8_cnn", ["analysis/r8_controls.py", "realdata_v2/results/r8_cnn", "/kaggle/input/**/real_v5_*_ip_seed*.json", C]),
    ("r8_mlp", ["analysis/r8_controls.py", "realdata_v2/results/r8_mlp", "/kaggle/input/**/mlp_v6_*_ip_seed*.json", C]),
    ("r8_yatc", ["-c", yatc_chain]),
]
preps = ["iscx2", "iscx_vpn_apps", "iscx_nonvpn_apps", "ustc2", "ustc_all", "ustc_malware", "vnat_apps"]
d = MK.make("packetdo-v8-controls", cells, preps=preps, lanes=3, threads=1,
            globs=["realdata_v2/results/r8_*", "realdata_v2/results/ts8_*"], datasets=("code", "iscx", "ustc"))
R5.finish(d, {"PRIOR": "/kaggle/temp/src/prior/real"}, marker="ts_v7")
m = json.load(open(f"{d}/kernel-metadata.json"))
m["kernel_sources"] = ["nakuls1nha/packetdo-v4-vnat-fetch", "nakuls1nha/packetdo-v5-vnat-fetch",
                       "nakuls1nha/packetdo-v5-real-a", "nakuls1nha/packetdo-v5-real-b",
                       "nakuls1nha/packetdo-v5-vnat-a", "nakuls1nha/packetdo-v5-vnat-b",
                       "nakuls1nha/packetdo-v6-mlp-a", "nakuls1nha/packetdo-v6-mlp-b", "nakuls1nha/packetdo-v5-yatc"]
json.dump(m, open(f"{d}/kernel-metadata.json", "w"), indent=1)
print(d)
