# Round 5: fetch the non-VPN VNAT captures that round 4 left out (larger than its 450 MB per-application
# budget), reading only the start of each: the packet reader scans at most the first 400,000 packets of a
# file, so each capture is cut at a packet boundary after 400,000 packets. HTTP range requests on the
# public release zip transfer only the compressed bytes needed. No credentials are used.
import io, json, os, re, sys, time, zipfile, urllib.request, shutil
from collections import defaultdict
URL = "https://archive.ll.mit.edu/datasets/vnat/VNAT_release_1.zip"
OUT = "/kaggle/working/vnat5"; os.makedirs(OUT, exist_ok=True)
MAX_PACKETS = 400_000      # = pcapio.load_classes(max_scan)
MAX_BYTES = 900e6         # safety stop per file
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

import struct
ROUND4_SELECTED = '{ "netflix": [  "nonvpn_netflix_capture1.pcap" ], "rdp": [  "nonvpn_rdp_capture3.pcap",  "nonvpn_rdp_capture4.pcap",  "nonvpn_rdp_capture2.pcap",  "nonvpn_rdp_capture1.pcap",  "nonvpn_rdp_capture_5.pcap" ], "rsync": [  "nonvpn_rsync_newcapture1.pcap" ], "scp": [  "nonvpn_scp_newcapture1.pcap",  "nonvpn_scp_capture1.pcap" ], "sftp": [  "nonvpn_sftp_newcapture2.pcap",  "nonvpn_sftp_capture1.pcap",  "nonvpn_sftp_capture3.pcap" ], "skype": [  "nonvpn_skype-chat_capture1.pcap",  "nonvpn_skype-chat_capture2.pcap",  "nonvpn_skype-chat_capture13.pcap",  "nonvpn_skype-chat_capture5.pcap",  "nonvpn_skype-chat_capture21.pcap",  "nonvpn_skype-chat_capture35.pcap",  "nonvpn_skype-chat_capture51.pcap",  "nonvpn_skype-chat_capture46.pcap",  "nonvpn_skype-chat_capture43.pcap",  "nonvpn_skype-chat_capture49.pcap",  "nonvpn_skype-chat_capture54.pcap",  "nonvpn_skype-chat_capture23.pcap",  "nonvpn_skype-chat_capture33.pcap",  "nonvpn_skype-chat_capture7.pcap",  "nonvpn_skype-chat_capture30.pcap",  "nonvpn_skype-chat_capture29.pcap",  "nonvpn_skype-chat_capture10.pcap",  "nonvpn_skype-chat_capture41.pcap",  "nonvpn_skype-chat_capture15.pcap",  "nonvpn_skype-chat_capture38.pcap",  "nonvpn_skype-chat_capture26.pcap",  "nonvpn_skype-chat_capture24.pcap",  "nonvpn_skype-chat_capture16.pcap",  "nonvpn_skype-chat_capture37.pcap",  "nonvpn_skype-chat_capture42.pcap",  "nonvpn_skype-chat_capture52.pcap",  "nonvpn_skype-chat_capture50.pcap",  "nonvpn_skype-chat_capture25.pcap",  "nonvpn_skype-chat_capture14.pcap",  "nonvpn_skype-chat_capture53.pcap",  "nonvpn_skype-chat_capture8.pcap",  "nonvpn_skype-chat_capture44.pcap",  "nonvpn_skype-chat_capture34.pcap",  "nonvpn_skype-chat_capture17.pcap",  "nonvpn_skype-chat_capture45.pcap",  "nonvpn_skype-chat_capture36.pcap",  "nonvpn_skype-chat_capture6.pcap",  "nonvpn_skype-chat_capture18.pcap",  "nonvpn_skype-chat_capture9.pcap",  "nonvpn_skype-chat_capture22.pcap",  "nonvpn_skype-chat_capture48.pcap",  "nonvpn_skype-chat_capture32.pcap",  "nonvpn_skype-chat_capture19.pcap",  "nonvpn_skype-chat_capture40.pcap",  "nonvpn_skype-chat_capture28.pcap",  "nonvpn_skype-chat_capture20.pcap",  "nonvpn_skype-chat_capture27.pcap",  "nonvpn_skype-chat_capture11.pcap",  "nonvpn_skype-chat_capture31.pcap",  "nonvpn_skype-chat_capture12.pcap",  "nonvpn_skype-chat_capture39.pcap",  "nonvpn_skype-chat_capture47.pcap",  "nonvpn_skype-chat_capture3.pcap" ], "ssh": [  "nonvpn_ssh_capture4.pcap",  "nonvpn_ssh_capture2.pcap",  "nonvpn_ssh_capture1.pcap",  "nonvpn_ssh_capture3.pcap",  "nonvpn_ssh_capture5.pcap" ], "vimeo": [  "nonvpn_vimeo_capture1.pcap" ], "voip": [  "nonvpn_voip_capture3.pcap",  "nonvpn_voip_capture2.pcap",  "nonvpn_voip_capture1.pcap" ], "youtube": [  "nonvpn_youtube_capture2.pcap",  "nonvpn_youtube_capture3.pcap",  "nonvpn_youtube_capture4.pcap",  "nonvpn_youtube_capture1.pcap" ]}'
t0 = time.time()
f = RangeFile(URL)
z = zipfile.ZipFile(f)
infos = z.infolist()
round4 = {n for v in json.loads(ROUND4_SELECTED).values() for n in v}
todo = [i for i in infos if os.path.basename(i.filename).startswith("nonvpn_") and i.filename.endswith(".pcap")
        and os.path.basename(i.filename) not in round4]
print("to read:", [(os.path.basename(i.filename), round(i.file_size / 1e6, 1)) for i in todo], flush=True)
got = {}
for i in sorted(todo, key=lambda x: x.file_size):
    name = os.path.basename(i.filename)
    with z.open(i) as src, open(os.path.join(OUT, name), "wb") as out:
        gh = src.read(24)
        magic = gh[:4]
        endian = "<" if magic in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
        out.write(gh)
        n, nb = 0, 24
        while n < MAX_PACKETS and nb < MAX_BYTES:
            rh = src.read(16)
            if len(rh) < 16:
                break
            incl = struct.unpack(endian + "IIII", rh)[2]
            body = src.read(incl)
            if len(body) < incl:
                break
            out.write(rh); out.write(body); n += 1; nb += 16 + incl
    got[name] = {"packets_kept": n, "bytes_kept": nb, "file_size": i.file_size, "complete": nb >= i.file_size}
    print(f"{name}: {n} packets, {nb/1e6:.1f} of {i.file_size/1e6:.1f} MB at {time.time()-t0:.0f}s", flush=True)
json.dump(got, open(f"{OUT}/selected_round5.json", "w"), indent=1)
print("done", time.time() - t0, flush=True)
