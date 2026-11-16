"""Download one large file over several HTTP range requests at once, then check its md5.

Zenodo limits each connection to about 0.4 MB/s, so a single stream is slow. Parts already on disk are kept,
so an interrupted run resumes.
Usage: python scripts/fetch_ranges.py <url> <out_file> [md5] [connections]
"""
import hashlib
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "indonesia-flood-whatif"}
PART = 16 << 20


def get(url, start, end, tries=7):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA | {"Range": f"bytes={start}-{end}"})
            with urllib.request.urlopen(req, timeout=180) as r:
                data, total = r.read(), int(r.headers["Content-Range"].rsplit("/", 1)[1])
            if len(data) != end - start + 1 and start + len(data) != total:
                raise IOError(f"short read: {len(data)} bytes")
            return data, total
        except Exception as e:
            if k == tries - 1:
                raise
            time.sleep(min(60, 2 ** k))
            print(f"  retry after: {e}", flush=True)


def fetch(url, out, md5=None, workers=12):
    if os.path.exists(out) and md5 and hashlib.md5(open(out, "rb").read()).hexdigest() == md5:
        print("already downloaded:", out)
        return
    size = get(url, 0, 0)[1]
    parts_dir = out + ".parts"
    os.makedirs(parts_dir, exist_ok=True)
    jobs = [(s, min(s + PART, size) - 1) for s in range(0, size, PART)]

    def one(job):
        s, e = job
        path = os.path.join(parts_dir, f"{s:012d}")
        if not (os.path.exists(path) and os.path.getsize(path) == e - s + 1):
            data = get(url, s, e)[0]
            with open(path + ".tmp", "wb") as f:
                f.write(data)
            os.replace(path + ".tmp", path)
        return path

    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        paths = list(ex.map(one, jobs))
    h = hashlib.md5()
    with open(out, "wb") as f:
        for p in paths:
            data = open(p, "rb").read()
            h.update(data)
            f.write(data)
    if md5 and h.hexdigest() != md5:
        raise SystemExit(f"md5 mismatch: {h.hexdigest()} != {md5}")
    for p in paths:
        os.remove(p)
    os.rmdir(parts_dir)
    print(f"downloaded {size / 1e6:.0f} MB in {time.time() - t0:.0f}s, md5 {'ok' if md5 else h.hexdigest()}: {out}")


if __name__ == "__main__":
    fetch(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None, int(sys.argv[4]) if len(sys.argv) > 4 else 12)
