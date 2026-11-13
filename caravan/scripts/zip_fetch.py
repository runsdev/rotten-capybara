"""List or extract members of a remote zip via HTTP range requests, without downloading it.

Usage: python scripts/zip_fetch.py URL                      # list members
       python scripts/zip_fetch.py URL 'glob' [out_dir]     # extract matching members
"""
import fnmatch
import io
import re
import sys
import urllib.request
import zipfile
from pathlib import Path


def get(url, start, end):
    req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read(), r.headers.get("Content-Range", "")


class HttpFile(io.RawIOBase):
    def __init__(self, url):
        self.url, self.pos = url, 0
        self.size = int(re.search(r"/(\d+)$", get(url, 0, 0)[1]).group(1))

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos

    def seek(self, off, whence=0):
        self.pos = (off, self.pos + off, self.size + off)[whence]
        return self.pos

    def readinto(self, b):
        if self.pos >= self.size:
            return 0
        data = get(self.url, self.pos, min(self.pos + len(b), self.size) - 1)[0]
        b[:len(data)] = data
        self.pos += len(data)
        return len(data)


if __name__ == "__main__":
    z = zipfile.ZipFile(io.BufferedReader(HttpFile(sys.argv[1]), buffer_size=1 << 20))
    names = z.namelist()
    if len(sys.argv) == 2:
        print("\n".join(n for n in names if not n.endswith(".csv") or "/timeseries/" not in n))
        print(f"{len(names)} members ({sum('/timeseries/' in n for n in names)} timeseries)")
    else:
        for n in fnmatch.filter(names, sys.argv[2]):
            print(z.extract(n, sys.argv[3] if len(sys.argv) > 3 else "."))
