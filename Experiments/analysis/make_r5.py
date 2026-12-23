"""Round-5 kernels: build the code overlay from the current tree and write kernel folders."""
import base64, io, json, os, sys, tarfile
sys.path.insert(0, "/home/user/kaggle")
import make_kernel as MK
SRC = "/home/user/v2/Experiments"
KEEP_DIRS = ("etbert_v2", "yatc_v2", "e1_operator_validity", "benchmark", "packetdo", "realdata_v2")


def overlay_b64():
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for d in KEEP_DIRS:
            for root, dirs, files in os.walk(os.path.join(SRC, d)):
                dirs[:] = [x for x in dirs if x not in ("__pycache__", "results", "results_v2", "results_v3", "cache", "data")]
                for f in files:
                    if f.endswith(".py"):
                        p = os.path.join(root, f)
                        t.add(p, arcname="./" + os.path.relpath(p, SRC))
    return base64.b64encode(buf.getvalue()).decode()


def finish(d, env_extra, marker="BYTE_ATTR"):
    p = f"{d}/run.py"
    s = open(p).read()
    anchor = 'print("code tree:", sorted(os.listdir(src)), flush=True)\n'
    assert s.count(anchor) == 1
    ov = ('import base64, io\nCODE_OVERLAY = "' + overlay_b64() + '"\n'
          'tarfile.open(fileobj=io.BytesIO(base64.b64decode(CODE_OVERLAY)), mode="r:gz").extractall(src)  # round-5 code over the dataset tree\n'
          f'print("overlay applied:", "{marker}" in open(os.path.join(src, "realdata_v2/run_real_v2.py")).read() + open(os.path.join(src, "e1_operator_validity/run_e5_v3.py")).read(), flush=True)\n')
    s = s.replace(anchor, anchor + ov)
    a = 'PRIOR=src + "/prior/real",'
    assert s.count(a) == 1
    s = s.replace(a, ", ".join(f'{k}="{v}"' for k, v in env_extra.items()) + ",")
    open(p, "w").write(s)
    return d
