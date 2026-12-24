"""Round-10 kernels: ITC-Net-blend-60 (modern Android app traffic, TLS 1.3) audit, controls and timestamp tests.

Each kernel downloads the captures itself (public Mendeley API, no credentials), so the two run in parallel."""
import json, os, sys
sys.path.insert(0, "/home/user/kaggle")
import make_kernel as MK
import make_r5 as R5
import base64, io, tarfile

EXTRA = ["analysis/r8_controls.py"]


def overlay_b64():
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for d in R5.KEEP_DIRS:
            for root, dirs, files in os.walk(os.path.join(R5.SRC, d)):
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
GLOBS = ["realdata_v2/results/real_v5_itc_apps_*", "realdata_v2/results/r10_*", "realdata_v2/results/ts10_*",
         "realdata_v2/cache/itc_apps_stats*", "realdata_v2/cache/itc_apps_v3.pkl"]


def run_cell(seed, refop):
    a = ["realdata_v2/run_real_v2.py", "run", "--task", "itc_apps", "--mask", "ip", "--seed", str(seed),
         "--models", "cnn,rf,xgb", "--extra"] + (["--refop"] if refop else [])
    return (f"real10_itc_apps_ip_s{seed}", a)


def build(name, cells, tag, lanes):
    d = MK.make(name, cells, preps=["itc_apps"], lanes=lanes, threads=1, globs=GLOBS, datasets=("code",))
    R5.finish(d, {"PRIOR": "/kaggle/input/none", "BYTE_ATTR": "1", "RUN_TAG": "real_v5"}, marker="itc_apps")
    p = f"{d}/run.py"; s = open(p).read()
    a = 'DATA_ROOTS="/kaggle/input"'
    assert s.count(a) == 1; s = s.replace(a, 'DATA_ROOTS="/kaggle/temp/itc"')
    a = "procs = []\n"
    assert s.count(a) == 1
    s = s.replace(a, 'fr = subprocess.run([sys.executable, "realdata_v2/fetch_itc_r10.py", "/kaggle/temp/itc", out], cwd=src, env=env)\n'
                     'print("fetch exit", fr.returncode, "files", len(os.listdir("/kaggle/temp/itc")), f"at {time.time()-t0:.0f}s", flush=True)\n' + a, 1)
    s += ('# controls and saliency x spread on this kernel\'s runs (cache from the prep step)\n'
          f'subprocess.run([sys.executable, "analysis/r8_controls.py", "realdata_v2/results/r10_controls_{tag}", '
          '"realdata_v2/results/real_v5_itc_apps_ip_seed*.json", "/kaggle/temp/cache"], cwd=src, env=env)\n'
          'shutil.copy(os.path.join(env["CACHE"], "itc_apps_v3.pkl"), out) if os.path.exists(os.path.join(env["CACHE"], "itc_apps_v3.pkl")) else None\n'
          'for g in RESULT_GLOBS:\n    for f in glob.glob(os.path.join(src, g)):\n        shutil.copy(f, out)\n'
          'print("all done in %.0fs" % (time.time() - t0), flush=True)\n')
    open(p, "w").write(s)
    print(d)
    return d


build("packetdo-v10-itc-a", [run_cell(0, True), run_cell(1, True), run_cell(2, True)], "a", 3)
build("packetdo-v10-itc-b", [run_cell(3, False), run_cell(4, False),
                             ("ts10_scen", ["realdata_v2/ts_scen_r10.py", "--tasks", "itc_apps", "--out", "realdata_v2/results/ts10_scen_itc.json"]),
                             ("ts10_v7", ["realdata_v2/ts_v7.py", "--tasks", "itc_apps", "--out", "realdata_v2/results/ts10_v7_itc.json"]),
                             ("ts10_gap", ["realdata_v2/ts_gap_r8.py", "--tasks", "itc_apps", "--out", "realdata_v2/results/ts10_gap_itc.json"])], "b", 4)
