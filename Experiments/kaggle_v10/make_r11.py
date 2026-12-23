"""Round-11 kernel: field scores of the controls and explainers for the address-masked CNN runs of the seven older
tasks (seeds 0-2, the runs with references rebuilt by every operator), so that they can be scored against those
references locally (analysis/r11_refop.py). Same data, prep and code as packetdo-v8-controls, plus R8_DUMP=1."""
import json, sys
sys.path.insert(0, "/home/user/kaggle")
import make_kernel as MK
import make_r5 as R5
import base64, io, os, tarfile

EXTRA = ["analysis/r8_controls.py"]


def overlay_b64():  # as in make_r8/make_r10: the code tree plus the controls script
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for dd in R5.KEEP_DIRS:
            for root, dirs, files in os.walk(os.path.join(R5.SRC, dd)):
                dirs[:] = [x for x in dirs if x not in ("__pycache__", "results", "results_v2", "results_v3", "cache", "data")]
                for f in files:
                    if f.endswith(".py"):
                        p = os.path.join(root, f)
                        t.add(p, arcname="./" + os.path.relpath(p, R5.SRC))
        for f in EXTRA:
            t.add(os.path.join(R5.SRC, f), arcname="./" + f)
    return base64.b64encode(buf.getvalue()).decode()


R5.overlay_b64 = overlay_b64

C = "/kaggle/temp/cache"
chain = ("import os, subprocess, sys\n"
         "os.makedirs('realdata_v2/results', exist_ok=True)\n"
         f"subprocess.run([sys.executable, 'analysis/r8_controls.py', 'realdata_v2/results/r11_cnn', '/kaggle/input/**/real_v5_*_ip_seed[012].json', '{C}'])\n")
cells = [("r11_cnn", ["-c", chain])]
preps = ["iscx2", "iscx_vpn_apps", "iscx_nonvpn_apps", "ustc2", "ustc_all", "ustc_malware", "vnat_apps"]
d = MK.make("packetdo-v11-refop", cells, preps=preps, lanes=1, threads=1,
            globs=["realdata_v2/results/r11_*"], datasets=("code", "iscx", "ustc"))
R5.finish(d, {"PRIOR": "/kaggle/temp/src/prior/real", "R8_DUMP": "1"}, marker="ts_v7")
m = json.load(open(f"{d}/kernel-metadata.json"))
m["kernel_sources"] = ["nakuls1nha/packetdo-v4-vnat-fetch", "nakuls1nha/packetdo-v5-vnat-fetch",
                       "nakuls1nha/packetdo-v5-real-a", "nakuls1nha/packetdo-v5-real-b",
                       "nakuls1nha/packetdo-v5-vnat-a", "nakuls1nha/packetdo-v5-vnat-b"]
json.dump(m, open(f"{d}/kernel-metadata.json", "w"), indent=1)
print(d)
