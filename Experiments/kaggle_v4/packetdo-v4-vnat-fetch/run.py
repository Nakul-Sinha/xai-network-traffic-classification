# Fetch the non-VPN PCAPs of the public VNAT dataset (MIT Lincoln Laboratory) by HTTP range requests
# on the release zip, so only the selected members are transferred. No credentials are used.
import io, json, os, re, sys, time, zipfile, urllib.request, shutil
from collections import defaultdict
URL = "https://archive.ll.mit.edu/datasets/vnat/VNAT_release_1.zip"
OUT = "/kaggle/working/vnat"; os.makedirs(OUT, exist_ok=True)
BUDGET_PER_APP = 450e6      # bytes of PCAP per application (non-VPN), at least one file each
BLOCK = 8 << 20

class RangeFile(io.RawIOBase):
    def __init__(self, url):
        self.url, self.pos, self.cache = url, 0, (None, b"")
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=120) as r:
            self.size = int(r.headers["Content-Length"])
            print("size", self.size, "accept-ranges", r.headers.get("Accept-Ranges"), flush=True)
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off)
        return self.pos
    def _get(self, start, end):
        for attempt in range(8):
            try:
                req = urllib.request.Request(self.url, headers={"Range": f"bytes={start}-{end}"})
                with urllib.request.urlopen(req, timeout=300) as r:
                    return r.read()
            except Exception as e:
                print("retry", attempt, e, flush=True); time.sleep(5 * (attempt + 1))
        raise RuntimeError("range read failed")
    def read(self, n=-1):
        if n is None or n < 0: n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0: return b""
        cs, cb = self.cache
        if cs is not None and cs <= self.pos and self.pos + n <= cs + len(cb):
            b = cb[self.pos - cs:self.pos - cs + n]
        elif n > BLOCK:
            b = self._get(self.pos, self.pos + n - 1)
        else:
            end = min(self.size, self.pos + BLOCK) - 1
            cb = self._get(self.pos, end); self.cache = (self.pos, cb); b = cb[:n]
        self.pos += len(b); return b
    def readinto(self, buf):
        b = self.read(len(buf)); buf[:len(b)] = b; return len(b)

t0 = time.time()
f = RangeFile(URL)
z = zipfile.ZipFile(f)
infos = z.infolist()
listing = [{"name": i.filename, "size": i.file_size, "csize": i.compress_size} for i in infos]
json.dump(listing, open(f"{OUT}/listing.json", "w"), indent=1)
print(len(infos), "members", flush=True)
for i in infos[:400]:
    print(i.filename, i.file_size, flush=True)
apps = defaultdict(list)
for i in infos:
    b = os.path.basename(i.filename)
    m = re.match(r"nonvpn_([a-z]+)", b)
    if m and b.endswith(".pcap"):
        apps[m.group(1)].append(i)
print({a: (len(v), sum(x.file_size for x in v)) for a, v in apps.items()}, flush=True)
got = {}
for a, v in sorted(apps.items()):
    v = sorted(v, key=lambda x: x.file_size)
    tot, take = 0, []
    for i in v:  # smallest first: more files (and so more flows and sessions) per byte
        if take and tot + i.file_size > BUDGET_PER_APP:
            continue
        take.append(i); tot += i.file_size
    got[a] = [os.path.basename(i.filename) for i in take]
    for i in take:
        dst = os.path.join(OUT, os.path.basename(i.filename))
        with z.open(i) as src, open(dst, "wb") as out:
            shutil.copyfileobj(src, out, 4 << 20)
        print(f"{a}: {os.path.basename(i.filename)} {i.file_size/1e6:.1f} MB at {time.time()-t0:.0f}s", flush=True)
json.dump(got, open(f"{OUT}/selected.json", "w"), indent=1)
print("done", time.time() - t0, flush=True)
