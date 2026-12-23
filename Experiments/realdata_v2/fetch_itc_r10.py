"""Round 10: fetch the ITC-Net-blend-60 captures of the chosen applications (run inside a Kaggle kernel).

ITC-Net-blend-60 (Mendeley Data, CC BY 4.0; doi 10.17632/ssv23kfcgs.3 and the records of scenarios B-E) holds
one RAR archive per application and scenario. For every application in run_real_v2.ITC_APPS_BY_ARCHIVE and
every scenario A-E this script downloads the archive from the public Mendeley API, extracts it, and copies
each capture to DEST/itc_<app>_<scenario>_<k>.pcap (k counts the captures of that archive in name order),
keeping at most LIMIT bytes of whole records of a classic pcap (the loaders read at most 400k packets per file).
It also counts, on the first 30k packets of each capture, the TLS ClientHellos and ServerHellos and their
versions, the TCP timestamp option, UDP/443 and the TCP flows, and writes everything to OUT/itc_fetch.json.

Usage: python realdata_v2/fetch_itc_r10.py DEST OUT
"""
import concurrent.futures as cf, datetime, json, os, re, shutil, struct, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MEND = {"A": ("ssv23kfcgs", 3), "B": ("3zggb53m4x", 3), "C": ("gp8r347j38", 3), "D": ("mcmf627yh5", 3), "E": ("gdtnnfyr7s", 3)}
LIMIT = 80 * 2 ** 20
UA = {"User-Agent": "research-fetch/1.0"}


def get(url, timeout=120):
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception as e:
            print("retry", a, url[:100], e, flush=True); time.sleep(3 * (a + 1))
    return None


def download(url, path):
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(path, "wb") as f:
                shutil.copyfileobj(r, f, 4 << 20)
            return True
        except Exception as e:
            print("retry", a, os.path.basename(path), e, flush=True); time.sleep(5 * (a + 1))
    return False


def extract(arc, dest):
    for cmd in (["unrar", "x", "-o+", "-inul", arc, dest + "/"], ["7z", "x", "-y", f"-o{dest}", arc]):
        if shutil.which(cmd[0]):
            if subprocess.run(cmd, capture_output=True).returncode == 0:
                return cmd[0]
    return "fail"


def copy_capture(src, dst):
    """Copy a capture; a classic pcap keeps whole records up to LIMIT bytes. Returns (bytes written, truncated)."""
    with open(src, "rb") as f:
        head = f.read(24)
        if head[:4] not in (b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d"):
            shutil.copy(src, dst); return os.path.getsize(dst), False
        e = "<" if head[:4] in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
        n = 24
        with open(dst, "wb") as o:
            o.write(head)
            while True:
                h = f.read(16)
                if len(h) < 16:
                    return n, False
                incl = struct.unpack(e + "I", h[8:12])[0]
                d = f.read(incl)
                if len(d) < incl:
                    return n, False
                if n + 16 + incl > LIMIT:
                    return n, True
                o.write(h); o.write(d); n += 16 + incl


def packets(f, max_pk=200_000):
    head = f.read(4)
    if head in (b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d"):
        le = head in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1"); e = "<" if le else ">"
        ns = head in (b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d")
        rest = f.read(20); lt = struct.unpack(e + "I", rest[16:20])[0] & 0xFFFF
        n = 0
        while n < max_pk:
            h = f.read(16)
            if len(h) < 16: break
            ts, tu, incl, orig = struct.unpack(e + "IIII", h)
            d = f.read(incl)
            if len(d) < incl: break
            n += 1; yield lt, ts + tu / (1e9 if ns else 1e6), d
    elif head == b"\x0a\x0d\x0d\x0a":
        bl = f.read(4); bom = f.read(4); e = "<" if bom == b"\x4d\x3c\x2b\x1a" else ">"
        L = struct.unpack(e + "I", bl)[0]; f.read(L - 12)
        lts, tsres, n = [], [], 0
        while n < max_pk:
            h = f.read(8)
            if len(h) < 8: break
            bt, L = struct.unpack(e + "II", h)
            body = f.read(L - 8)
            if len(body) < L - 8: break
            if bt == 1:
                lts.append(struct.unpack(e + "H", body[0:2])[0]); tsres.append(1e6)
            elif bt == 6:
                iid, th, tl, incl, orig = struct.unpack(e + "IIIII", body[:20])
                n += 1; yield lts[iid] if iid < len(lts) else 1, ((th << 32) | tl) / tsres[iid if iid < len(tsres) else 0], body[20:20 + incl]
            elif bt == 3:
                n += 1; yield lts[0] if lts else 1, 0.0, body[4:]
            elif bt == 0x0A0D0D0A:
                lts, tsres = [], []
    else:
        return

OFF = {101: 0, 228: 0, 12: 0, 14: 0, 113: 16, 276: 20, 0: 4}
def ip_of(lt, d):
    if lt == 1:
        et, off = d[12:14], 14
        if et == b"\x81\x00": et, off = d[16:18], 18
        return d[off:], et
    off = OFF.get(lt)
    if off is None: return None, None
    if lt == 113: return d[16:], d[14:16]
    if lt == 276: return d[20:], d[0:2]
    v = d[off] >> 4 if len(d) > off else 0
    return d[off:], (b"\x08\x00" if v == 4 else b"\x86\xdd" if v == 6 else b"")

def tls_versions(pl):
    """Return ('ch', has13) or ('sh', ver) for a TLS handshake record starting a TCP payload."""
    if len(pl) < 6 or pl[0] != 0x16 or pl[1] != 0x03: return None
    hs = pl[5]
    if hs not in (1, 2): return None
    p = 9
    try:
        legacy = pl[p:p + 2]; p += 2 + 32
        sid = pl[p]; p += 1 + sid
        if hs == 1:
            cs = int.from_bytes(pl[p:p + 2], "big"); p += 2 + cs
            cm = pl[p]; p += 1 + cm
        else:
            p += 2 + 1
        ext_end = p + 2 + int.from_bytes(pl[p:p + 2], "big"); p += 2
        while p + 4 <= min(ext_end, len(pl)):
            t = int.from_bytes(pl[p:p + 2], "big"); l = int.from_bytes(pl[p + 2:p + 4], "big"); v = pl[p + 4:p + 4 + l]
            if t == 43:
                if hs == 1: return ("ch", b"\x03\x04" in bytes(v[1:][i:i + 2] for i in range(0, len(v) - 1, 2)) if False else any(v[1 + i:3 + i] == b"\x03\x04" for i in range(0, len(v) - 1, 2)))
                return ("sh", v[:2].hex())
            p += 4 + l
        return ("ch", False) if hs == 1 else ("sh", legacy.hex())
    except Exception:
        return None

def analyse(f, max_pk=200_000):
    s = dict(pk=0, ipv4=0, ipv6=0, tcp=0, udp=0, udp443=0, tcp443=0, tcp_ts=0, ch=0, ch13=0, sh=0, sh13=0, sh12=0, lt=set(), t0=None, t1=None)
    flows = set()
    for lt, ts, d in packets(f, max_pk):
        s["pk"] += 1; s["lt"].add(lt)
        if ts: s["t0"] = ts if s["t0"] is None else min(s["t0"], ts); s["t1"] = ts if s["t1"] is None else max(s["t1"], ts)
        ip, et = ip_of(lt, d)
        if ip is None: continue
        if et == b"\x86\xdd": s["ipv6"] += 1; continue
        if et != b"\x08\x00" or len(ip) < 20 or ip[0] >> 4 != 4: continue
        s["ipv4"] += 1; ihl = (ip[0] & 15) * 4; proto = ip[9]
        if proto == 17 and len(ip) >= ihl + 8:
            s["udp"] += 1; sp, dp = struct.unpack(">HH", ip[ihl:ihl + 4])
            if 443 in (sp, dp): s["udp443"] += 1
        elif proto == 6 and len(ip) >= ihl + 20:
            s["tcp"] += 1; sp, dp = struct.unpack(">HH", ip[ihl:ihl + 4])
            if 443 in (sp, dp): s["tcp443"] += 1
            k = tuple(sorted([(ip[12:16], sp), (ip[16:20], dp)])); flows.add(k)
            doff = (ip[ihl + 12] >> 4) * 4; opts = ip[ihl + 20:ihl + doff]
            i = 0
            while i < len(opts):
                o = opts[i]
                if o == 0: break
                if o == 1: i += 1; continue
                if o == 8: s["tcp_ts"] += 1; break
                if i + 1 >= len(opts) or opts[i + 1] < 2: break
                i += opts[i + 1]
            tv = tls_versions(ip[ihl + doff:])
            if tv:
                if tv[0] == "ch": s["ch"] += 1; s["ch13"] += int(bool(tv[1]))
                else:
                    s["sh"] += 1; s["sh13"] += int(tv[1] == "0304"); s["sh12"] += int(tv[1] == "0303")
    s["lt"] = sorted(s["lt"]); s["tcp_flows"] = len(flows)
    for k in ("t0", "t1"):
        if s[k]: s[k] = datetime.datetime.utcfromtimestamp(s[k]).isoformat()
    return s


def job(sc, archive, slug, url, size, dest):
    tmp = tempfile.mkdtemp(dir="/kaggle/temp" if os.path.isdir("/kaggle/temp") else None)
    rec = {"scenario": sc, "app": slug, "archive": archive, "size": size, "captures": []}
    try:
        arc = os.path.join(tmp, "a.rar")
        t0 = time.time()
        if not download(url, arc):
            rec["err"] = "download"; return rec
        rec["download_s"] = round(time.time() - t0, 1)
        x = os.path.join(tmp, "x"); os.makedirs(x)
        rec["extract"] = extract(arc, x)
        os.remove(arc)
        caps = sorted(os.path.relpath(os.path.join(r, f), x) for r, _, fs in os.walk(x) for f in fs
                      if f.lower().endswith((".pcap", ".pcapng")))
        for k, rel in enumerate(caps):
            p = os.path.join(x, rel)
            ext = ".pcapng" if rel.lower().endswith(".pcapng") else ".pcap"
            dst = os.path.join(dest, f"itc_{slug}_{sc}_{k:02d}{ext}")
            n, cut = copy_capture(p, dst)
            c = {"name": os.path.basename(dst), "original": rel, "original_bytes": os.path.getsize(p), "bytes": n, "truncated": cut}
            try:
                with open(dst, "rb") as fh:
                    c["stats"] = analyse(fh, 30_000)
            except Exception as e:
                c["err"] = repr(e)
            rec["captures"].append(c)
    except Exception as e:
        rec["err"] = repr(e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return rec


def main():
    from realdata_v2.run_real_v2 import ITC_APPS_BY_ARCHIVE
    dest, out = sys.argv[1], sys.argv[2]
    os.makedirs(dest, exist_ok=True); os.makedirs(out, exist_ok=True)
    if not shutil.which("unrar") and not shutil.which("7z"):
        subprocess.run("apt-get install -y -q unrar p7zip-full", shell=True)
    jobs = []
    for sc, (did, ver) in MEND.items():
        b = get(f"https://data.mendeley.com/public-api/datasets/{did}/files?folder_id=root&version={ver}")
        files = {}
        for f in json.loads(b.decode()) if b else []:
            files[re.sub(r"\.rar$", "", (f.get("filename") or "").strip(), flags=re.I).lower()] = f
        for archive, slug in ITC_APPS_BY_ARCHIVE.items():
            f = files.get(archive.lower())
            if f is None:
                print("missing", sc, archive, flush=True); continue
            cd = f.get("content_details") or {}
            jobs.append((sc, archive, slug, cd.get("download_url"), cd.get("size")))
    print(len(jobs), "archives,", round(sum(j[4] or 0 for j in jobs) / 1e9, 2), "GB", flush=True)
    t0 = time.time(); res = []
    with cf.ThreadPoolExecutor(4) as ex:
        for r in ex.map(lambda j: job(*j, dest), jobs):
            res.append(r)
            print(r["scenario"], r["app"], r.get("extract"), len(r["captures"]), r.get("err", ""), f"{time.time()-t0:.0f}s", flush=True)
    json.dump({"jobs": res, "limit_bytes": LIMIT, "seconds": round(time.time() - t0)}, open(os.path.join(out, "itc_fetch.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
