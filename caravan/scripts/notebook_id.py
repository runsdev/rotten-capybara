"""Bahasa Indonesia version of the Flood What-If notebook. Used by scripts/build_notebook.py --id.

cells_id() lists the Indonesian cells in the order of the English cells in build_notebook.py. Each entry is
(hash, kind, source), or None for an English cell that the Indonesian notebook leaves out. Identifiers stay English;
comments, messages, chart labels, table headings and the names of methods and levels are translated.

translate() refuses to build unless, for every cell:
  - the English cell is unchanged since it was translated: `hash` is the first 8 hex digits of the SHA-1 of its
    source (None for the two cells that only hold embedded data). When the English changes, update the Indonesian
    cell and paste the new hash from the error message;
  - a code cell is the same program as the English one: identical once comments are dropped and string literals
    are blanked, with the same expressions in the same order inside every f-string;
  - an English string literal has one Indonesian form everywhere and no two share one, because many of them are
    dictionary keys and column names used across cells.

Terms: river basin = DAS (daerah aliran sungai); flood day = hari banjir; satellite-mapped = terpetakan satelit;
news-reported = diberitakan; record = catatan; alert level = tingkat kerawanan (Very high = Sangat tinggi,
High = Tinggi, Elevated = Agak tinggi, Typical = Biasa; not the official Waspada/Siaga/Awas, because the output is
not a warning); hit rate = tingkat deteksi; false alarm = alarm palsu; base rate = proporsi dasar;
held-out = disisihkan; confidence interval = selang kepercayaan (SK). Numbers in prose use Indonesian punctuation
(0,787 and 43.978); code output keeps Python's.
"""
import ast
import hashlib
import json
import re

import nbformat as nbf

ISLANDS = {"Sumatra": "Sumatera", "Java": "Jawa", "Kalimantan": "Kalimantan", "Sulawesi": "Sulawesi", "Papua": "Papua",
           "Maluku": "Maluku", "Bali & Nusa Tenggara": "Bali dan Nusa Tenggara"}
# the "changes" note of the Groundsource extract, as written by scripts/groundsource_extract.py, and its translation
CHANGES_EN = ("Events whose point-on-surface lies in an Indonesian DELUGE test basin, each capped at 7 days from its start date, "
              "reduced to one bit per basin and day (1 = at least one event under way).")
CHANGES_ID = ("Kejadian yang titik-pada-permukaannya (point-on-surface) berada di dalam DAS uji DELUGE di Indonesia, masing-masing "
              "dibatasi paling lama 7 hari sejak tanggal mulainya, diringkas menjadi satu bit per DAS dan hari "
              "(1 = setidaknya satu kejadian sedang berlangsung).")


def cells_id(data):
    assert data["news_info"]["changes"] == CHANGES_EN, "the extract's 'changes' note was reworded: update CHANGES_EN and CHANGES_ID"
    news_info = data["news_info"] | {"changes": CHANGES_ID}
    basin_labels = {str(k): [ISLANDS[v[0]], v[1]] for k, v in data["labels"].items()}
    return [
("e2faa89b", "md", r"""# Indonesia Flood What-If

Memperkirakan seberapa mungkin terjadi **banjir sungai yang terlihat oleh satelit** di sebuah daerah aliran sungai (DAS) di Indonesia, berdasarkan hujan beberapa waktu terakhir dan kebasahan tanah.

Notebook ini berjalan dari awal sampai akhir dengan data terbuka:

1. Mengunduh hanya bagian yang diperlukan (533 MB) dari [DELUGE](https://zenodo.org/records/23733318), yang menghubungkan 43.978 hari banjir yang terpetakan satelit dengan 11.124 DAS di seluruh dunia, beserta cuaca harian ERA5-Land dari 1999 sampai 2026. DELUGE berlisensi CC BY 4.0; peta banjir yang menjadi sumbernya (Global Flood Database, UNOSAT, WorldFloods) tetap mengikuti ketentuan masing-masing penyedianya.
2. Menyusun fitur: hujan 7 dan 30 hari terakhir serta kelembapan tanah lapisan atas, baik nilai mentahnya maupun nilai relatif terhadap catatan DAS itu sendiri.
3. Melatih model *gradient boosting* dengan semua DAS di luar Indonesia. Contoh "tidak banjir" diambil dari hari-hari lain di DAS yang sama, sehingga model belajar *kapan* banjir terjadi, bukan *di mana satelit memotret*.
4. Menguji model pada 123 DAS di Indonesia dengan 416 hari banjir terpetakan, dibandingkan dengan pembanding yang hanya memakai hujan, setelah validasi silang pada DAS di seluruh dunia yang belum pernah dilihat model.
5. Menguji sekali lagi dengan catatan yang belum pernah dilihat model dan dikumpulkan dengan cara lain: banjir yang diberitakan media ([Groundsource](https://zenodo.org/records/18647054), CC BY 4.0), dengan lebih dari 58.000 hari banjir di DAS yang sama.
6. Berakhir dalam keadaan **siap menerima masukan**: panggil `predict(...)` atau gunakan penggeser (*slider*).

**Waktu jalan:** sekitar 4 menit dari folder kosong dengan 2 inti CPU, setara Colab versi gratis (terukur: 2,6 menit untuk mengunduh 533 MB dari Zenodo, yang kecepatannya berubah-ubah, dan sekitar 1,5 menit untuk komputasi). Pemakaian memori tertinggi 3,2 GB. Pilih *Runtime → Run all*; GPU tidak diperlukan. Jika `RUN_ABLATIONS = True`, empat model pembanding ikut dilatih, sekitar 40 detik lebih lama.

**Apa yang diprediksi, dan apa yang tidak.** Hari banjir berasal dari citra satelit (MODIS, Sentinel dan lainnya). Banjir di bawah awan dan banjir kecil sering terlewat, sehingga hari "tanpa banjir" bisa saja sebenarnya banjir. Keluarannya adalah peringkat seberapa rawan banjir suatu kondisi *bagi DAS itu*, bukan peringatan dan bukan peluang yang bisa dijadikan dasar tindakan.

**Cara membaca angka.** Teks memakai tanda baca Indonesia (koma untuk desimal, titik untuk ribuan), sedangkan keluaran kode memakai format Python (titik untuk desimal, koma untuk ribuan). Nama variabel dan fungsi tetap berbahasa Inggris.

*English version: `indonesia_flood_whatif.ipynb`.*
"""),
("fdbf1f08", "code", r"""# Paket. Colab sudah memiliki sebagian besar; numcodecs membaca larik cuaca yang terkompresi.
# pip mungkin menulis "you may need to restart the kernel": tidak perlu, karena paket yang dipasangnya belum dimuat.
%pip install -q numcodecs pyarrow shapely scikit-learn ipywidgets matplotlib joblib"""),
("28dc29a6", "code", r"""import io, os, re, json, time, zlib, base64, zipfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

DATA_DIR = os.environ.get("WHATIF_DATA", "flood_whatif_data")
DELUGE_ZIP = "https://zenodo.org/api/records/23733318/files/DELUGE_Spatial_Timeseries.zip/content"
NE_COUNTRIES = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_admin_0_countries.geojson"
RUN_ABLATIONS = os.environ.get("WHATIF_ABLATIONS") == "1"   # ubah menjadi True untuk ikut melatih empat model pembanding
os.makedirs(DATA_DIR, exist_ok=True)
rng = np.random.default_rng(0)"""),
("e8181219", "md", r"""## 1. Mengunduh data terbuka

DELUGE dikemas sebagai satu berkas zip berukuran 6,4 GB. Kode di bawah tidak mengunduh semuanya: ia membaca daftar isi zip lewat HTTP dan hanya mengambil berkas yang diperlukan, beberapa sekaligus. Setiap berkas dicocokkan dengan *checksum* yang tersimpan di dalam zip, dan berkas yang sudah ada di disk dilewati, sehingga menjalankan ulang notebook ini cepat."""),
("a8a9d302", "code", r"""UA = {"User-Agent": "indonesia-flood-whatif-notebook"}

def http_get(url, start=None, end=None, tries=7):
    headers = dict(UA)
    if start is not None:
        headers["Range"] = f"bytes={start}-{end}"
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=180) as r:
                data, info = r.read(), r.headers
            if start is not None and len(data) != end - start + 1:
                raise IOError(f"data terpotong: {len(data)} dari {end - start + 1} byte")
            return data, info
        except Exception as e:
            if k == tries - 1:
                raise
            wait = min(60, 2 ** k)
            print(f"  mencoba lagi dalam {wait} detik setelah: {e}")
            time.sleep(wait)


class RemoteFile(io.RawIOBase):
    # Tampilan hanya-baca atas sebuah URL yang bisa di-seek, agar modul zipfile dapat membaca direktori arsip.
    def __init__(self, url):
        self.url, self.pos = url, 0
        self.size = int(re.search(r"/(\d+)$", http_get(url, 0, 0)[1]["Content-Range"]).group(1))
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = (off, self.pos + off, self.size + off)[whence]
        return self.pos
    def readinto(self, b):
        if self.pos >= self.size:
            return 0
        data = http_get(self.url, self.pos, min(self.pos + len(b), self.size) - 1)[0]
        b[:len(data)] = data
        self.pos += len(data)
        return len(data)


def fetch_zip_members(url, pattern, out_dir, workers=8, part=16 << 20, slack=64 << 10):
    remote = RemoteFile(url)
    zf = zipfile.ZipFile(io.BufferedReader(remote, buffer_size=1 << 20))
    want = [i for i in zf.infolist() if not i.is_dir() and re.match(pattern, i.filename)]
    todo = [i for i in want if not (os.path.exists(os.path.join(out_dir, i.filename))
                                    and os.path.getsize(os.path.join(out_dir, i.filename)) == i.file_size)]
    print(f"{len(want)} berkas diperlukan, {len(todo)} perlu diunduh ({sum(i.compress_size for i in todo) / 1e6:.0f} MB)")
    end = lambda i: i.header_offset + 30 + len(i.filename.encode()) + slack + i.compress_size
    # berkas kecil yang bersebelahan diambil dalam satu permintaan; berkas besar dipecah menjadi beberapa bagian paralel
    groups, cur = [], []
    for i in sorted(todo, key=lambda i: i.header_offset):
        if cur and (end(i) - cur[0].header_offset > part or i.compress_size > part):
            groups.append(cur); cur = []
        cur.append(i)
        if i.compress_size > part:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    jobs = []
    for gi, g in enumerate(groups):
        a, b = g[0].header_offset, min(end(g[-1]), remote.size) - 1
        jobs += [(gi, s, min(s + part, b + 1) - 1) for s in range(a, b + 1, part)]
    with ThreadPoolExecutor(workers) as ex:
        parts = list(ex.map(lambda j: (j[0], j[1], http_get(url, j[1], j[2])[0]), jobs))
    done = 0
    for gi, g in enumerate(groups):
        buf = b"".join(d for k, _, d in sorted(parts, key=lambda p: p[1]) if k == gi)
        base = g[0].header_offset
        for i in g:
            h = i.header_offset - base
            assert buf[h:h + 4] == b"PK\x03\x04", f"header lokal rusak pada {i.filename}"
            n, e = int.from_bytes(buf[h + 26:h + 28], "little"), int.from_bytes(buf[h + 28:h + 30], "little")
            raw = buf[h + 30 + n + e: h + 30 + n + e + i.compress_size]
            data = raw if i.compress_type == zipfile.ZIP_STORED else zlib.decompress(raw, -15)
            assert zlib.crc32(data) & 0xFFFFFFFF == i.CRC, f"checksum tidak cocok pada {i.filename}"
            path = os.path.join(out_dir, i.filename)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            done += 1
    print(f"{done} berkas diunduh dan diverifikasi")


t0 = time.time()
fetch_zip_members(DELUGE_ZIP,
                  r"^(A_Spatial/(attributes\.csv|basins\.geoparquet)$|B_Timeseries/meteorology\.zarr/"
                  r"(basin|date|total_precipitation|volumetric_soil_water_layer_1)/)", DATA_DIR)
ne_path = os.path.join(DATA_DIR, "ne_50m_admin_0_countries.geojson")
if not os.path.exists(ne_path):
    open(ne_path, "wb").write(http_get(NE_COUNTRIES)[0])
print(f"data siap dalam {time.time() - t0:.0f} detik")"""),
("f1c716cd", "md", r"""## 2. Memuat data cuaca dan catatan banjir

Data cuaca disimpan sebagai larik Zarr v3. Sebuah pembaca kecil mendekode potongan datanya (*chunk*) langsung dengan `numcodecs`, sehingga tidak bergantung pada versi paket `zarr` yang terpasang di lingkungan Anda."""),
("7a4106ea", "code", r"""import numcodecs

def read_zarr_v3(path):
    meta = json.load(open(os.path.join(path, "zarr.json")))
    shape, chunk = meta["shape"], meta["chunk_grid"]["configuration"]["chunk_shape"]
    dtype = np.dtype({"float32": "f4", "float64": "f8", "int64": "i8", "int32": "i4"}[meta["data_type"]])
    out = np.full(shape, meta.get("fill_value", 0) if dtype.kind != "f" else np.nan, dtype)
    for idx in np.ndindex(*[-(-s // c) for s, c in zip(shape, chunk)]):
        chunk_path = os.path.join(path, "c", *map(str, idx))
        if not os.path.exists(chunk_path):      # zarr tidak menyimpan chunk yang hanya berisi nilai pengisi
            continue
        raw = open(chunk_path, "rb").read()
        for c in reversed(meta["codecs"]):
            name = c["name"]
            if name == "blosc":
                raw = numcodecs.Blosc().decode(raw)
            elif name == "zstd":
                raw = numcodecs.Zstd().decode(raw)
            elif name == "gzip":
                raw = numcodecs.GZip().decode(raw)
            elif name == "bytes":
                endian = "<" if c.get("configuration", {}).get("endian", "little") == "little" else ">"
                arr = np.frombuffer(raw, dtype=dtype.newbyteorder(endian)).reshape(chunk)
            else:
                raise ValueError(f"codec tidak didukung: {name}")
        sl = tuple(slice(i * c, min((i + 1) * c, s)) for i, c, s in zip(idx, chunk, shape))
        out[sl] = arr[tuple(slice(0, x.stop - x.start) for x in sl)]
    return out

Z = os.path.join(DATA_DIR, "B_Timeseries/meteorology.zarr")
dates = pd.Timestamp("1970-01-01") + pd.to_timedelta(read_zarr_v3(f"{Z}/date"), unit="D")
basin_ids = read_zarr_v3(f"{Z}/basin")
P = read_zarr_v3(f"{Z}/total_precipitation")              # mm per hari, DAS x hari
S = read_zarr_v3(f"{Z}/volumetric_soil_water_layer_1")    # m3/m3, 7 cm teratas tanah
P = np.nan_to_num(P, nan=0.0); P[P < 0] = 0               # ERA5-Land memuat nilai negatif kecil (artefak)
import warnings
with warnings.catch_warnings():                           # beberapa DAS pulau kecil sama sekali tidak punya data tanah
    warnings.simplefilter("ignore", RuntimeWarning)
    S = np.where(np.isnan(S), np.nanmedian(S, axis=1, keepdims=True), S)
S = np.nan_to_num(S, nan=float(np.nanmedian(S)))
T = len(dates)
print(f"{len(basin_ids):,} DAS x {T:,} hari, {dates[0].date()} sampai {dates[-1].date()}")

basins = pd.read_parquet(os.path.join(DATA_DIR, "A_Spatial/basins.geoparquet"), columns=["flood_event_dates", "geometry"])
assert (basins.index.to_numpy() == basin_ids).all(), "urutan DAS berbeda antarberkas"
att = pd.read_csv(os.path.join(DATA_DIR, "A_Spatial/attributes.csv")).set_index("HYBAS_ID").loc[basin_ids]
events = {}
for i, s in enumerate(basins.flood_event_dates):
    ts = np.searchsorted(dates.values, pd.to_datetime(s.split(", ")).values)
    events[i] = sorted({int(t) for t in ts if 0 <= t < T})
print(f"{sum(len(v) for v in events.values()):,} hari banjir terpetakan")"""),
("e34dbf91", "code", r"""import shapely

ne = {f["properties"]["ADM0_A3"]: (shapely.geometry.shape(f["geometry"]), f["properties"]["SUBREGION"])
      for f in json.load(open(ne_path))["features"]}
geom = shapely.from_wkb(basins.geometry.values)
idn_poly = ne["IDN"][0]
in_idn = shapely.contains(idn_poly, shapely.point_on_surface(geom))      # DAS uji di Indonesia
touch_idn = shapely.intersects(idn_poly, geom)                           # tidak pernah dipakai untuk melatih
lat = shapely.get_y(shapely.point_on_surface(geom))
tropical = np.abs(lat) < 23.44
sea = shapely.union_all([p for p, s in ne.values() if s == "South-Eastern Asia"])
touch_sea = shapely.intersects(sea, geom)                                 # untuk model pembanding
print(f"DAS di Indonesia: {in_idn.sum()} (uji); menyentuh Indonesia: {touch_idn.sum()} (tidak dipakai untuk melatih)")"""),
("11cf5f6e", "md", r"""### Hujan di sekitar hari banjir terpetakan

Sebelum memilih fitur, lihat dulu datanya: rata-rata hujan, sebagai anomali terstandar, pada hari-hari di sekitar setiap banjir yang terpetakan."""),
("a63721c5", "code", r"""import matplotlib.pyplot as plt
LAGS = np.arange(-30, 6)
_mu, _sd = P.mean(1), P.std(1) + 1e-6

def composite(mask):
    ev = np.array([(i, t) for i in np.flatnonzero(mask) for t in events[i] if 30 <= t < T - 5])
    z = [((P[ev[:, 0], ev[:, 1] + L] - _mu[ev[:, 0]]) / _sd[ev[:, 0]]).mean() for L in LAGS]
    return np.array(z), len(ev)

fig, ax = plt.subplots(figsize=(7, 3))
for name, mask, color in [("Seluruh dunia, di luar Indonesia", ~touch_idn, "#2a78d6"), ("Indonesia", in_idn, "#eb6834")]:
    z, n = composite(mask)
    ax.plot(LAGS, z, color=color, lw=2, label=f"{name} ({n:,} hari banjir)")
    print(f"{name}: anomali hujan tertinggi {LAGS[z.argmax()]} hari dari tanggal pemetaan")
ax.axhline(0, color="#898781", lw=1); ax.axvline(0, color="#c3c2b7", lw=1)
ax.set_xlabel("Hari dari tanggal banjir terpetakan"); ax.set_ylabel("Anomali hujan (simpangan baku)")
ax.set_title("Hujan di atas normal selama sebulan, memuncak di hari-hari terakhir", loc="left", fontsize=11)
ax.legend(frameon=False, fontsize=8); plt.tight_layout(); plt.show()"""),
("8d5489c1", "md", r"""## 3. Fitur

Untuk setiap DAS dan hari:

| Fitur | Arti |
|---|---|
| `rain_7d`, `rain_30d` | hujan 7 dan 30 hari terakhir, dalam mm |
| `soil` | kelembapan tanah lapisan atas, m³/m³ |
| `rain_7d_rel`, `rain_30d_rel` | hujan yang sama dibagi nilai persentil ke-99 DAS itu |
| `soil_rel` | kelembapan tanah lapisan atas yang diskalakan ke rentang DAS itu sendiri (0 = 1% hari terkering, 1 = 1% hari terbasah) |
| atribut DAS | log luas, hujan tahunan rata-rata, indeks kekeringan (*aridity*), kemiringan, ketinggian, suhu (HydroATLAS) |

Panjang jendela waktunya diambil dari grafik di atas. Hujan berada di atas normal sepanjang bulan sebelum banjir terpetakan dan memuncak pada beberapa hari terakhir; untuk banjir di Indonesia, hujan melonjak tiga hari sebelum tanggal pemetaan. Jendela 7 hari menangkap puncaknya dan jendela 30 hari menangkap masa basahnya."""),
("60a72edc", "code", r"""# hujan 7 dan 30 hari terakhir untuk setiap DAS dan hari, dihitung per blok DAS agar hemat memori
R7, R30 = np.empty(P.shape, np.float32), np.empty(P.shape, np.float32)
for a in range(0, P.shape[0], 1024):
    c = np.concatenate([np.zeros((len(P[a:a + 1024]), 1)), np.cumsum(P[a:a + 1024], axis=1, dtype=np.float64)], axis=1)
    for k, R in ((7, R7), (30, R30)):
        R[a:a + 1024, k - 1:] = c[:, k:] - c[:, :T - k + 1]
        R[a:a + 1024, :k - 1] = c[:, 1:k]
del c
Q7 = np.quantile(R7, 0.99, axis=1) + 1e-3
Q30 = np.quantile(R30, 0.99, axis=1) + 1e-3
S_LO, S_HI = np.quantile(S, 0.01, axis=1), np.quantile(S, 0.99, axis=1) + 1e-4

STATIC = ["pre_mm_syr", "ari_ix_sav", "slp_dg_sav", "ele_mt_sav", "tmp_dc_syr"]
stat = np.c_[np.log10(att["area"].to_numpy(float)), att[STATIC].to_numpy(float)]
FEATURES = ["rain_7d", "rain_30d", "soil", "rain_7d_rel", "rain_30d_rel", "soil_rel", "log_area"] + STATIC

def features(i, t):
    i, t = np.asarray(i), np.asarray(t)
    return np.c_[R7[i, t], R30[i, t], S[i, t], R7[i, t] / Q7[i], R30[i, t] / Q30[i],
                 (S[i, t] - S_LO[i]) / (S_HI[i] - S_LO[i]), stat[i]]
print(f"{len(FEATURES)} fitur")"""),
("1dc45ea0", "md", r"""## 4. Melatih model dengan data dari bagian dunia lain

Setiap hari banjir di luar Indonesia menjadi contoh positif. Contoh negatifnya sepuluh hari acak dari **DAS yang sama**, berjarak sedikitnya sepuluh hari dari banjir terpetakan mana pun di DAS itu. Kendala monoton membuat model mengikuti akal sehat: hujan yang lebih banyak atau tanah yang lebih basah tidak akan pernah menurunkan prediksi."""),
("c44bae54", "code", r"""from sklearn.ensemble import HistGradientBoostingClassifier

def training_rows(mask, neg_per_pos=10, buffer=10, drop_year=None):
    I, Tt, y = [], [], []
    for i in np.where(mask)[0]:
        pos = [t for t in events[i] if t >= 30 and (drop_year is None or dates[t].year != drop_year)]
        if not pos:
            continue
        bad = np.zeros(T, bool); bad[:30] = True
        for t in events[i]:
            bad[max(t - buffer, 0):t + buffer + 1] = True
        cand = np.flatnonzero(~bad)
        neg = rng.choice(cand, size=min(len(cand), neg_per_pos * len(pos)), replace=False)
        I += [i] * (len(pos) + len(neg)); Tt += pos + list(neg); y += [1] * len(pos) + [0] * len(neg)
    return np.array(I), np.array(Tt), np.array(y)

MONO = [1, 1, 1, 1, 1, 1] + [0] * (1 + len(STATIC))
PARAMS = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, monotonic_cst=MONO, random_state=0)
def train(mask, drop_year=None):
    I, Tt, y = training_rows(mask, drop_year=drop_year)
    return HistGradientBoostingClassifier(**PARAMS).fit(features(I, Tt), y), (I, Tt, y)

t0 = time.time()
model, (I_tr, T_tr, y_tr) = train(~touch_idn)
n_pos = int(y_tr.sum())
print(f"dilatih dengan {n_pos:,} hari banjir dari {(~touch_idn).sum():,} DAS di luar Indonesia dalam {time.time() - t0:.0f} detik")"""),
("f8360a57", "md", r"""### Kurva pelatihan

Selama pelatihan, scikit-learn menyisihkan 10% dari baris-baris ini secara acak (DAS yang sama, proporsi banjir yang sama) dan melatih pohon-pohonnya dengan 90% sisanya. Setelah setiap putaran *boosting*, kedua bagian diberi skor. *Log loss* yang lebih rendah lebih baik; kurva data sisihan yang berbalik naik berarti model menghafal baris latihnya."""),
("9ea73d84", "code", r"""fig, ax = plt.subplots(figsize=(7, 3))
ax.plot(-model.train_score_, color="#2a78d6", lw=2, label="baris yang dipakai melatih pohon (90%)")
ax.plot(-model.validation_score_, color="#eb6834", lw=2, label="baris yang disisihkan (10%)")
ax.set_xlabel("Putaran boosting"); ax.set_ylabel("Log loss")
ax.set_title("Loss pada data sisihan terus turun, makin lambat, sampai putaran ke-300", loc="left", fontsize=11)
ax.legend(frameon=False, fontsize=8); plt.tight_layout(); plt.show()
v = -model.validation_score_
stop = "tidak pernah terpicu" if model.n_iter_ == PARAMS["max_iter"] else f"menghentikan pelatihan pada putaran {model.n_iter_}"
print(f"log loss data sisihan: {v[0]:.4f} sebelum pelatihan, {v[100]:.4f} setelah 100 putaran, {v[-1]:.4f} setelah {model.n_iter_} putaran; "
      f"terendah pada putaran {v.argmin()}, jadi penghentian dini {stop}")"""),
("b9a7cea2", "md", r"""### Validasi silang pada DAS yang belum pernah dilihat

Baris sisihan di atas berasal dari DAS yang juga dipakai melatih model. Pemeriksaan yang lebih ketat membagi DAS latih menjadi lima kelompok, melatih dengan empat kelompok dan memberi skor pada kelompok kelima, sehingga setiap DAS yang diberi skor benar-benar baru bagi model. Baris tanpa banjir berasal dari DAS yang sama dengan baris banjir, jadi skornya mengukur *kapan* banjir terjadi, bukan *di mana*. Acuannya adalah hujan 7 hari (relatif terhadap catatan DAS) saja. Baris tanpa banjir di sini berjarak sedikitnya 10 hari dari banjir mana pun, sedangkan uji Indonesia di bawah mempertahankan semua hari yang berjarak lebih dari 3 hari dari banjir, sehingga kedua skor tidak dapat dibandingkan langsung."""),
("7b21acdb", "code", r"""from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score, log_loss

X_tr = features(I_tr, T_tr)
cv = []
for k, (a, b) in enumerate(GroupKFold(n_splits=5).split(X_tr, y_tr, groups=I_tr)):
    p = HistGradientBoostingClassifier(**PARAMS).fit(X_tr[a], y_tr[a]).predict_proba(X_tr[b])[:, 1]
    cv.append({"lipatan": k + 1, "jumlah DAS": len(np.unique(I_tr[b])), "hari banjir": int(y_tr[b].sum()),
               "ROC AUC": roc_auc_score(y_tr[b], p), "hanya hujan 7 hari, ROC AUC": roc_auc_score(y_tr[b], X_tr[b, 3]),
               "presisi rata-rata": average_precision_score(y_tr[b], p), "log loss": log_loss(y_tr[b], p)})
CV = pd.DataFrame(cv).set_index("lipatan")
print(f"ROC AUC pada DAS yang belum pernah dilihat: {CV['ROC AUC'].mean():.3f} ± {CV['ROC AUC'].std():.3f} antarlipatan "
      f"(hanya hujan 7 hari: {CV['hanya hujan 7 hari, ROC AUC'].mean():.3f}); "
      f"proporsi banjir {y_tr.mean():.3f}, yaitu presisi rata-rata sebuah tebakan acak")
CV.round(3)"""),
("28394254", "md", r"""## 5. Uji pada Indonesia

Indonesia tidak pernah dilihat model saat pelatihan. Untuk tiap DAS dari 123 DAS-nya, setiap hari dari 2002 sampai 2016 (tahun-tahun ketika banjirnya dipetakan) diberi skor, dan setiap hari banjir terpetakan diberi peringkat terhadap hari-hari lain di DAS itu. Peringkat 0,5 setara tebakan acak; 1,0 berarti hari banjir itu adalah hari paling rawan banjir dalam catatan. Hari-hari yang berjarak tiga hari atau kurang dari sebuah banjir tidak diikutkan, karena tanggal citra bisa lebih lambat daripada banjirnya. Selang kepercayaan dihitung dengan mengambil sampel ulang 38 tanggal banjir."""),
("96d4bd13", "code", r"""t_lo, t_hi = np.searchsorted(dates.values, np.datetime64("2002-01-01")), np.searchsorted(dates.values, np.datetime64("2016-12-31"))
EI, ET, EY = [], [], []
for i in np.flatnonzero(in_idn):
    lab = np.zeros(T, int); amb = np.zeros(T, bool)
    for t in events[i]:
        amb[max(t - 3, 0):t + 4] = True
    for t in events[i]:
        lab[t], amb[t] = 1, False
    ts = np.array([t for t in range(t_lo, t_hi + 1) if not amb[t]])
    EI += [i] * len(ts); ET += list(ts); EY += list(lab[ts])
EI, ET, EY = map(np.array, (EI, ET, EY))

def flood_day_ranks(score):
    # peringkat tengah (mid-rank) skor setiap hari banjir di antara hari tanpa banjir di DAS yang sama
    rows = []
    for i in np.unique(EI[EY == 1]):
        m = EI == i
        neg = np.sort(score[m][EY[m] == 0])
        for t, v in zip(ET[m][EY[m] == 1], score[m][EY[m] == 1]):
            rows.append((t, (np.searchsorted(neg, v, "left") + np.searchsorted(neg, v, "right")) / 2 / len(neg)))
    return pd.DataFrame(rows, columns=["t", "rank"])

def report(name, r, boot=1000):
    by_date = r.groupby("t")["rank"].mean()
    bs = [by_date.sample(len(by_date), replace=True, random_state=s).mean() for s in range(boot)]
    return {"metode": name, "rata-rata peringkat": round(r["rank"].mean(), 3),
            "SK 95%": f"{np.quantile(bs, .025):.3f}-{np.quantile(bs, .975):.3f}",
            "masuk 20% teratas DAS": round((r["rank"] >= 0.80).mean(), 3),
            "5% teratas": round((r["rank"] >= 0.95).mean(), 3), "1% teratas": round((r["rank"] >= 0.99).mean(), 3)}

X_eval = features(EI, ET)
SCORES = {"model": model.predict_proba(X_eval)[:, 1], "hanya hujan 7 hari": X_eval[:, 3],
          "hanya hujan 30 hari": X_eval[:, 4], "hanya kelembapan tanah": X_eval[:, 5]}
ranks = {k: flood_day_ranks(s) for k, s in SCORES.items()}
results = pd.DataFrame([report(k, v) for k, v in ranks.items()]).set_index("metode")
print(f"{EY.sum()} hari banjir pada {len(np.unique(ET[EY == 1]))} tanggal di {len(np.unique(EI))} DAS di Indonesia")
results"""),
("b8eefb3f", "code", r"""# Apakah model lebih baik daripada tiap sinyal tunggal? Bootstrap berpasangan atas tanggal-tanggal banjir.
def paired(a, b, boot=2000):
    d = a.groupby("t")["rank"].mean() - b.groupby("t")["rank"].mean()
    bs = [d.sample(len(d), replace=True, random_state=s).mean() for s in range(boot)]
    return {"diff": round(float(d.mean()), 3), "lo": round(float(np.quantile(bs, .025)), 3), "hi": round(float(np.quantile(bs, .975)), 3)}

PAIRED = {k: paired(ranks["model"], ranks[k]) for k in ranks if k != "model"}
for k, v in PAIRED.items():
    verdict = "jelas lebih baik" if v["lo"] > 0 else "belum jelas lebih baik"
    print(f"model dikurangi {k}: {v['diff']:+.3f} (SK 95% {v['lo']:+.3f} sampai {v['hi']:+.3f}): {verdict}")

# Opsional: apakah letak geografis data latih atau lonjakan banjir tahun 2022 berpengaruh? Setiap model dibandingkan dengan model utama.
ABLATIONS = []
if RUN_ABLATIONS:
    for name, mask, dy in [("dilatih hanya di luar daerah tropis", ~touch_idn & ~tropical, None),
                           ("dilatih hanya di daerah tropis", ~touch_idn & tropical, None),
                           ("dilatih tanpa Asia Tenggara", ~touch_sea, None),
                           ("dilatih tanpa banjir tahun 2022", ~touch_idn, 2022)]:
        m2, (_, _, y2) = train(mask, drop_year=dy)
        n2 = int(y2.sum())
        r2 = flood_day_ranks(m2.predict_proba(X_eval)[:, 1])
        row = report(name, r2) | {"flood_days": n2, "vs_main": paired(r2, ranks["model"])}
        ABLATIONS.append(row)
        v = row["vs_main"]
        print(f"{name} ({n2:,} hari banjir): rata-rata peringkat {row['rata-rata peringkat']}, dikurangi model utama {v['diff']:+.3f} (SK 95% {v['lo']:+.3f} sampai {v['hi']:+.3f})")"""),
("55353647", "code", r"""import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.hist(ranks["model"]["rank"], bins=20, range=(0, 1), color="#2a78d6", edgecolor="white")
ax.axhline(len(ranks["model"]) / 20, color="#898781", lw=1)
ax.set_xlabel("Peringkat hari banjir di antara hari-hari 2002-2016 di DAS-nya (1 = paling rawan banjir)")
ax.set_ylabel("Hari banjir")
ax.set_title("Indonesia, tidak pernah dilihat saat pelatihan: hari banjir berperingkat tinggi", loc="left", fontsize=11)
ax.text(0.02, len(ranks["model"]) / 20 * 1.05, "hasil jika menebak acak", color="#52514e", fontsize=8)
plt.tight_layout(); plt.show()"""),
("48111b31", "md", r"""### Metrik baku

Rata-rata peringkat di atas sudah merupakan ROC AUC: peluang sebuah hari banjir mendapat skor lebih tinggi daripada hari tanpa banjir **di DAS yang sama**, dirata-ratakan atas semua hari banjir (kode di bawah mencocokkannya dengan scikit-learn). Versi gabungan memeringkat semua pasangan DAS-hari di Indonesia sekaligus, sehingga perbedaan *antar*-DAS ikut terhitung. Presisi rata-rata (*average precision*) tampak kecil karena hari banjir terpetakan jarang (proporsi dasarnya dicetak di bawah) dan satelit melewatkan banyak banjir, sehingga sebagian "alarm palsu" adalah banjir yang tidak dipetakan siapa pun.

Presisi rata-rata gabungan tidak membedakan model dari kelembapan tanah saja: nilainya bertumpu pada segelintir hari banjir di puncak peringkat gabungan. Untuk bagian teratas dari hari-hari tiap DAS sendiri, yang menjadi dasar tingkat kerawanan What-If, lihat kolom 1% teratas pada tabel hasil di atas."""),
("c248ce3d", "code", r"""per_basin = [(roc_auc_score(EY[m], SCORES["model"][m]), EY[m].sum()) for m in (EI == i for i in np.unique(EI[EY == 1]))]
auc_b, n_b = np.array(per_basin).T
assert np.isclose(np.average(auc_b, weights=n_b), ranks["model"]["rank"].mean())   # rata-rata peringkat = ROC AUC dalam DAS
METRICS = pd.DataFrame({k: {"ROC AUC dalam DAS (= rata-rata peringkat)": ranks[k]["rank"].mean(), "ROC AUC gabungan": roc_auc_score(EY, s),
                            "presisi rata-rata, gabungan": average_precision_score(EY, s)} for k, s in SCORES.items()}).T
print(f"proporsi dasar: {EY.mean():.3%} dari {len(EY):,} pasangan DAS-hari di Indonesia adalah hari banjir terpetakan (sama dengan presisi rata-rata sebuah tebakan acak)")
METRICS.round(4)"""),
("62e7244e", "md", r"""### Kurva ROC dan tingkat kerawanan

Tandai sebuah hari jika skornya termasuk x% teratas di antara hari-hari DAS itu. Maka x adalah tingkat alarm palsu, dan proporsi hari banjir terpetakan yang ikut ditandai adalah tingkat deteksi. Titik-titik pada grafik adalah tingkat kerawanan What-If: Agak tinggi, Tinggi dan Sangat tinggi menandai 20%, 5% dan 1% hari teratas sebuah DAS. Dalam tabel, presisi adalah proporsi hari yang ditandai yang memang hari banjir terpetakan, dan *lift* adalah presisi dibagi proporsi dasar.

**Presisi punya batas atas yang ditentukan oleh catatan banjir, bukan oleh model.** Kolom terakhir adalah presisi sebuah model sempurna: model yang menandai proporsi hari yang sama di tiap DAS dan menempatkan setiap hari banjir terpetakan di urutan teratas. Satelit memetakan begitu sedikit hari banjir di sini sehingga model sempurna pun akan keliru pada sebagian besar hari yang ditandainya. Bagian 6 mengulangi uji ini dengan catatan yang lebih lengkap."""),
("90c68fd3", "code", r"""COLORS = {"model": "#2a78d6", "hanya hujan 7 hari": "#eb6834", "hanya hujan 30 hari": "#1baf7a", "hanya kelembapan tanah": "#eda100"}
CUTS = [(0.99, "Sangat tinggi"), (0.95, "Tinggi"), (0.80, "Agak tinggi")]
x = np.linspace(0, 1, 501)
fig, ax = plt.subplots(figsize=(5.5, 4.6))
for k, r in ranks.items():
    ax.plot(x, (r["rank"].to_numpy()[:, None] >= 1 - x).mean(0), color=COLORS[k], lw=2, label=f"{k} (AUC {r['rank'].mean():.3f})")
ax.plot([0, 1], [0, 1], color="#898781", lw=1, ls="--", label="tebakan acak (AUC 0.5)")
for c, name in CUTS:
    hit = (ranks["model"]["rank"] >= c).mean()
    ax.scatter(1 - c, hit, s=36, color="#2a78d6", edgecolor="white", zorder=3)
    ax.annotate(f"{name}: {hit:.0%}", (1 - c, hit), xytext=(8, -4), textcoords="offset points", fontsize=8, color="#52514e")
ax.set_xlabel("Tingkat alarm palsu (proporsi hari tanpa banjir yang ditandai)"); ax.set_ylabel("Tingkat deteksi (proporsi hari banjir yang ditandai)")
ax.set_title("ROC dalam tiap DAS, Indonesia 2002-2016", loc="left", fontsize=11)
ax.legend(frameon=False, fontsize=8, loc="lower right"); plt.tight_layout(); plt.show()

# hari tanpa banjir diberi peringkat di antara hari tanpa banjir di DAS-nya sendiri, dengan mid-rank yang sama seperti flood_day_ranks
neg = EY == 0
g = pd.Series(SCORES["model"][neg]).groupby(EI[neg])
neg_rank = ((g.rank() - 0.5) / g.transform("size")).to_numpy()
fr, basin_years = ranks["model"]["rank"], len(np.unique(EI)) * (t_hi - t_lo + 1) / 365.25

def best_precision(floods, days, share):
    # model sempurna menandai proporsi `share` dari hari-hari tiap DAS dan mendahulukan hari banjir DAS itu
    return np.minimum(floods, share * days).sum() / (share * days.sum())

per_basin_days = pd.Series(EY).groupby(EI).agg(["sum", "size"])
rows = []
for c, name in CUTS:
    hits, fa = int((fr >= c).sum()), int((neg_rank >= c).sum())
    rows.append({"tingkat": name, "menandai teratas": f"{1 - c:.0%}", "hari banjir terdeteksi": hits, "terlewat": len(fr) - hits,
                 "alarm palsu": fa, "tingkat deteksi": hits / len(fr), "presisi": hits / (hits + fa),
                 "lift": hits / (hits + fa) / EY.mean(), "hari ditandai per DAS per tahun": (hits + fa) / basin_years,
                 "presisi model sempurna": best_precision(per_basin_days["sum"], per_basin_days["size"], 1 - c)})
LEVEL_TABLE = pd.DataFrame(rows).set_index("tingkat")
LEVEL_TABLE.round({"tingkat deteksi": 3, "presisi": 4, "lift": 1, "hari ditandai per DAS per tahun": 1, "presisi model sempurna": 4})"""),
("e36776a9", "md", r"""## 6. Uji kedua: banjir yang diberitakan media

Catatan satelit itu tipis: 416 hari banjir pada 38 tanggal selama lima belas tahun. Banjir di bawah awan, banjir singkat dan banjir kecil tidak pernah masuk ke dalamnya, sehingga banyak "alarm palsu" di atas mungkin saja banjir yang tidak dipetakan siapa pun.

[Groundsource](https://zenodo.org/records/18647054) (Mayo dkk., Google, 2026, CC BY 4.0) adalah catatan jenis lain: 2,6 juta kejadian banjir yang ditemukan dalam artikel berita, masing-masing dengan lokasi, tanggal mulai dan tanggal selesai. Sel berikut memuat ekstrak kecil yang dibuat untuk notebook ini oleh `scripts/groundsource_extract.py`. Untuk tiap DAS dari 123 DAS uji, ekstrak itu menyimpan satu bit per hari dari 2001 sampai awal 2026: apakah setidaknya satu banjir yang diberitakan sedang berlangsung di DAS itu? Sebuah kejadian dimasukkan ke DAS yang memuat sebuah titik di dalam wilayah yang dilaporkan; 288.395 kejadian jatuh di DAS uji.

Model dilatih dengan banjir terpetakan satelit di luar Indonesia dan belum pernah melihat catatan ini. Berita juga punya titik butanya sendiri: jumlah laporan naik tajam dari tahun ke tahun dan lebih banyak tentang kota, sehingga hari tanpa laporan tetap bukan bukti bahwa tidak ada banjir."""),
(None, "code", "# Ekstrak Groundsource untuk 123 DAS uji. NEWS_INFO mencatat asal data dan perubahan yang dibuat terhadapnya.\n"
               "# Setiap nilai didekode menjadi satu bit per hari: numpy.unpackbits(zlib.decompress(base64.b64decode(nilai))).\n"
               f"NEWS_INFO = {json.dumps(news_info, indent=4)}\n"
               f"NEWS_BITS = {data['news_bits']}"),
("46816930", "code", r"""IDN_ROWS = np.flatnonzero(in_idn)
d0 = int(np.searchsorted(dates.values, np.datetime64(NEWS_INFO["first_day"])))
n_news = min(NEWS_INFO["n_days"], T - d0)
NEWS = np.zeros((len(IDN_ROWS), T), bool)                     # DAS x hari: adakah banjir yang diberitakan?
SAT = np.zeros((len(IDN_ROWS), T), bool)                      # catatan satelit dengan susunan yang sama
DAILY = {k: np.empty((len(IDN_ROWS), T)) for k in SCORES}     # skor setiap metode untuk setiap hari di setiap DAS uji
for k, i in enumerate(IDN_ROWS):
    bits = np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(NEWS_BITS[str(int(basin_ids[i]))])), np.uint8))
    NEWS[k, d0:d0 + n_news] = bits[:n_news]
    SAT[k, events[i]] = True
    X = features(np.full(T, i), np.arange(T))
    DAILY["model"][k], DAILY["hanya hujan 7 hari"][k] = model.predict_proba(X)[:, 1], X[:, 3]
    DAILY["hanya hujan 30 hari"][k], DAILY["hanya kelembapan tanah"][k] = X[:, 4], X[:, 5]
news_end = dates[d0 + n_news - 1]
both = sum(NEWS[k, max(t - 3, 0):t + 4].any() for k, t in zip(*np.nonzero(SAT)))
print(f"catatan berita: {NEWS.sum():,} hari banjir di {NEWS.any(1).sum()} DAS, {NEWS_INFO['first_day']} sampai {news_end.date()}")
print(f"catatan satelit: {SAT.sum()} hari banjir di {SAT.any(1).sum()} DAS")
print(f"{both} dari {SAT.sum()} hari banjir terpetakan satelit ({both / SAT.sum():.0%}) disertai banjir yang diberitakan di DAS yang sama dalam rentang 3 hari")

years = np.arange(2002, news_end.year + 1)
fig, axes = plt.subplots(2, 1, figsize=(7, 3.8), sharex=True)
for ax, A, name, color in [(axes[0], SAT, "Terpetakan satelit", "#eb6834"), (axes[1], NEWS, "Diberitakan media", "#2a78d6")]:
    ax.bar(years, pd.Series(A.sum(0)).groupby(dates.year).sum().reindex(years, fill_value=0), color=color)
    ax.set_ylabel("Hari banjir")
    ax.set_title(f"{name}: {int(A.sum()):,} hari banjir di 123 DAS uji", loc="left", fontsize=10)
axes[1].set_xlabel(f"Tahun ({news_end.year} belum lengkap)")
plt.tight_layout(); plt.show()"""),
("3877cdc9", "md", r"""### Kemampuan memeringkat pada catatan berita

Ukurannya sama dengan Bagian 5: ROC AUC dalam tiap DAS, yaitu rata-rata peringkat sebuah hari banjir di antara hari tanpa banjir di DAS yang sama. Di sini setiap hari diberi skor dan tidak ada yang dikeluarkan, karena kejadian dalam berita punya tanggal mulai dan tanggal selesai.

Dua periode diberi skor secara terpisah. Pada 2002–2016, yaitu tahun-tahun uji satelit, laporan berita masih jarang. Sejak 2017 laporannya rapat, dan tahun-tahun ini tidak tercakup oleh uji satelit. Selang kepercayaan dihitung dengan mengambil sampel ulang bulan kalender secara utuh, karena banjir dalam bulan yang sama tidak saling bebas."""),
("43fd0f84", "code", r"""month = (dates.year * 12 + dates.month).to_numpy()
PERIODS = [("2002-2016", "2002-01-01", "2016-12-31"), (f"2017-{news_end.year}", "2017-01-01", str(news_end.date()))]

def window(a, b):
    return slice(int(np.searchsorted(dates.values, np.datetime64(a))), int(np.searchsorted(dates.values, np.datetime64(b))) + 1)

def flood_ranks(Y, S, w):
    # mid-rank setiap hari banjir di antara hari tanpa banjir di DAS yang sama dalam jendela waktu; rata-ratanya adalah ROC AUC dalam DAS
    out = []
    for y, s in zip(Y[:, w], S[:, w]):
        if y.any():
            neg = np.sort(s[~y])
            r = (np.searchsorted(neg, s[y], "left") + np.searchsorted(neg, s[y], "right")) / 2 / len(neg)
            out.append(pd.DataFrame({"month": month[w][y], "rank": r}))
    return pd.concat(out, ignore_index=True)

def month_ci(values, months, boot=2000):
    # selang 95% untuk rata-rata, dengan mengambil sampel ulang bulan kalender secara utuh
    g = values.groupby(months.to_numpy()).agg(["sum", "size"]).to_numpy()
    pick = np.random.default_rng(0).integers(0, len(g), (boot, len(g)))
    return np.quantile(g[pick, 0].sum(1) / g[pick, 1].sum(1), [.025, .975])

rows = []
for name, a, b in PERIODS:
    R = {k: flood_ranks(NEWS, s, window(a, b)) for k, s in DAILY.items()}
    for k, r in R.items():
        lo, hi = month_ci(r["rank"], r["month"])
        row = {"periode": name, "metode": k, "hari banjir": len(r), "ROC AUC dalam DAS": round(r["rank"].mean(), 3),
               "SK 95%": f"{lo:.3f}-{hi:.3f}", "model dikurangi metode ini (SK 95%)": ""}
        if k != "model":
            d = R["model"]["rank"] - r["rank"]
            lo, hi = month_ci(d, r["month"])
            row["model dikurangi metode ini (SK 95%)"] = f"{d.mean():+.3f} ({lo:+.3f} sampai {hi:+.3f})"
        rows.append(row)
NEWS_RESULTS = pd.DataFrame(rows).set_index(["periode", "metode"])
NEWS_RESULTS"""),
("1b993906", "md", r"""### Tingkat kerawanan terhadap kedua catatan

Sekarang tandai 1%, 5% dan 20% hari teratas tiap DAS dalam periode itu, lalu hitung berapa hari yang ditandai memang tercatat banjir. Baris satelit mengulang Bagian 5 dengan semua hari diikutkan, sehingga sedikit berbeda dari tabel di sana."""),
("d4cfb3e7", "code", r"""def level_table(Y, S, w):
    y, s = Y[:, w], S[:, w]
    pct = (pd.DataFrame(s).rank(axis=1).to_numpy() - 0.5) / s.shape[1]      # peringkat setiap hari di antara semua hari DAS-nya
    rows = []
    for c, name in CUTS:
        flag = pct >= c
        hits = int((flag & y).sum())
        rows.append({"tingkat": name, "menandai teratas": f"{1 - c:.0%}", "hari ditandai": int(flag.sum()), "di antaranya hari banjir": hits,
                     "tingkat deteksi": hits / y.sum(), "proporsi dasar": y.mean(), "presisi": hits / flag.sum(), "lift": hits / flag.sum() / y.mean(),
                     "presisi model sempurna": best_precision(y.sum(1), np.full(len(y), y.shape[1]), 1 - c)})
    return pd.DataFrame(rows).set_index("tingkat")

BOTH_LEVELS = pd.concat({f"satelit, {PERIODS[0][0]}": level_table(SAT, DAILY["model"], window(*PERIODS[0][1:])),
                         **{f"berita, {name}": level_table(NEWS, DAILY["model"], window(a, b)) for name, a, b in PERIODS}}, names=["catatan"])
BOTH_LEVELS.round({"tingkat deteksi": 3, "proporsi dasar": 4, "presisi": 4, "lift": 1, "presisi model sempurna": 4})"""),
("9a4690c0", "md", r"""**Apa yang ditunjukkan uji kedua**

- **Kemampuan memeringkat tetap bertahan.** ROC AUC dalam DAS adalah 0,781 pada banjir yang diberitakan tahun 2002–2016 dan 0,765 sejak 2017, dibandingkan 0,787 pada catatan satelit. Kedua catatan nyaris tidak tumpang-tindih (13% hari banjir satelit disertai laporan berita dalam rentang tiga hari), sehingga uji ini mendekati pemeriksaan yang independen.
- **Model kini jelas mengungguli setiap sinyal tunggal.** Dengan hari banjir 20 sampai 120 kali lebih banyak, selisih yang di Bagian 5 masih berada dalam rentang derau menjadi jelas pada kedua periode: model memeringkat hari banjir lebih tinggi daripada hujan 7 hari, hujan 30 hari, atau kelembapan tanah saja.
- **Presisi mengikuti catatan, bukan model.** Pada hari Sangat tinggi, presisi naik dari 0,4% (satelit) menjadi 7,9% (berita, 2002–2016) lalu 39% (berita, sejak 2017) dengan model dan aturan penandaan yang sama. Yang berubah adalah banyaknya banjir yang termuat dalam catatan, seperti terlihat pada kolom model sempurna. Laporan berita juga tidak lengkap, sehingga proporsi sebenarnya dari hari Sangat tinggi yang disertai banjir di suatu tempat di dalam DAS tidak diketahui.
- ***Lift* turun ketika catatan makin penuh** (5,8; 6,4; dan 3,2 kali proporsi dasar). Sejak 2017, sepuluh DAS memiliki banjir yang diberitakan pada lebih dari sepertiga dari seluruh hari, dan DAS yang paling sering diberitakan pada 72% hari, sehingga hampir tidak ada ruang di atas proporsi dasar. *Lift* tidak dapat dibandingkan antarcatatan; ROC AUC dapat."""),
("4c530668", "md", r"""## 7. Siap menerima masukan

`predict(basin, rain_7d_mm, rain_30d_mm, soil_wetness_pct)` memberi skor pada sebuah skenario untuk satu DAS di Indonesia. Hasilnya dibandingkan dengan **setiap hari dalam catatan DAS itu tahun 1999–2026**, jadi "lebih tinggi daripada 97% hari" berarti hanya 3% hari yang sebenarnya terjadi tampak lebih rawan banjir.

Tingkat kerawanan, dan seberapa sering hari banjir terpetakan di Indonesia mencapainya pada uji di atas:"""),
(None, "code", f"""# DAS uji di Indonesia: pulau, provinsi (Natural Earth admin-1), dan kota besar jika ada yang terletak di dalamnya.
BASIN_LABELS = {json.dumps(basin_labels)}
CITY = {json.dumps({str(k): v for k, v in data["cities"].items()})}"""),
("69c60eb9", "code", r"""IDN = [int(basin_ids[i]) for i in np.flatnonzero(in_idn)]
IDX = {int(b): i for i, b in enumerate(basin_ids)}

def label(b):
    isl, prov = BASIN_LABELS.get(str(b), ("Indonesia", ""))
    city = CITY.get(str(b))
    return (f"sekitar {city} · " if city else "") + f"{prov}, {isl} · DAS {b}"

# setiap hari dalam catatan tiap DAS di Indonesia (sudah diberi skor di Bagian 6), agar sebuah skenario bisa diberi peringkat terhadapnya
RECORD = {b: np.sort(DAILY["model"][k]) for k, b in enumerate(IDN)}

LEVELS = [(0.99, "Sangat tinggi"), (0.95, "Tinggi"), (0.80, "Agak tinggi"), (0.0, "Biasa")]
reach = {name: float((ranks["model"]["rank"] >= cut).mean()) for cut, name in LEVELS}
for cut, name in LEVELS[:-1]:
    print(f"{name:13s} = {100 - cut * 100:.0f}% hari teratas DAS; dicapai oleh {reach[name]:.0%} hari banjir terpetakan di Indonesia")

def predict(basin, rain_7d_mm, rain_30d_mm, soil_wetness_pct):
    # Memberi skor pada sebuah skenario untuk satu DAS di Indonesia. soil_wetness_pct: 0 = 1% hari terkering, 100 = 1% hari terbasah.
    i = IDX[int(basin)]
    rain_30d_mm = max(rain_30d_mm, rain_7d_mm)            # hujan 30 hari mencakup 7 hari terakhir
    w = min(max(soil_wetness_pct, 0), 100) / 100
    soil = S_LO[i] + w * (S_HI[i] - S_LO[i])
    x = np.r_[rain_7d_mm, rain_30d_mm, soil, rain_7d_mm / Q7[i], rain_30d_mm / Q30[i], w, stat[i]][None, :]
    p = float(model.predict_proba(x)[0, 1])
    pct = float(np.searchsorted(RECORD[int(basin)], p, "right") / len(RECORD[int(basin)]))
    level = next(name for cut, name in LEVELS if pct >= cut)
    return {"das": label(basin), "tingkat": level, "lebih_tinggi_dari_persen_hari": round(100 * pct, 1), "skor_model": round(p, 4)}

JAKARTA = 5060008510
print(predict(JAKARTA, rain_7d_mm=60, rain_30d_mm=250, soil_wetness_pct=50))
print(predict(JAKARTA, rain_7d_mm=250, rain_30d_mm=600, soil_wetness_pct=95))"""),
("e3cac9ea", "code", r"""def plot_history(basin, start="2002-01-01", end="2016-12-31"):
    # Model dijalankan ulang pada cuaca sebenarnya, dengan hari banjir terpetakan satelit ditandai.
    i = IDX[int(basin)]
    t = np.arange(np.searchsorted(dates.values, np.datetime64(start)), np.searchsorted(dates.values, np.datetime64(end)))
    p = model.predict_proba(features(np.full(len(t), i), t))[:, 1]
    pct = np.searchsorted(RECORD[int(basin)], p, "right") / len(RECORD[int(basin)])
    fig, ax = plt.subplots(figsize=(10, 2.8))
    ax.plot(dates[t], 100 * pct, color="#2a78d6", lw=0.6)
    for e in events[i]:
        if t[0] <= e <= t[-1]:
            ax.axvline(dates[e], color="#eb6834", lw=1.5)
    ax.set_ylim(0, 101); ax.set_ylabel("Lebih tinggi daripada % hari")
    ax.set_title(f"{label(basin)}: skor model (biru) dan banjir terpetakan satelit (jingga)", loc="left", fontsize=10)
    plt.tight_layout(); plt.show()

plot_history(JAKARTA)"""),
("613fcc48", "code", r"""import ipywidgets as W
from IPython.display import display

options = sorted(((label(b), b) for b in IDN), key=lambda o: (CITY.get(str(o[1])) is None, o[0]))
pick = W.Dropdown(options=options, value=JAKARTA, description="DAS", layout=W.Layout(width="95%"))
r7 = W.FloatSlider(description="Hujan 7 hari (mm)", min=0, max=400, step=5, style={"description_width": "150px"}, layout=W.Layout(width="95%"))
r30 = W.FloatSlider(description="Hujan 30 hari (mm)", min=0, max=1200, step=10, style={"description_width": "150px"}, layout=W.Layout(width="95%"))
sw = W.FloatSlider(description="Kebasahan tanah (%)", min=0, max=100, step=1, value=50, style={"description_width": "150px"}, layout=W.Layout(width="95%"))
out = W.Output()

def set_basin(change=None):
    i = IDX[int(pick.value)]
    r7.max, r30.max = float(np.ceil(R7[i].max() / 10) * 10), float(np.ceil(R30[i].max() / 10) * 10)
    r7.value, r30.value = float(np.median(R7[i])), float(np.median(R30[i]))
    show()

def show(change=None):
    res = predict(pick.value, r7.value, r30.value, sw.value)
    out.clear_output()
    with out:
        print(f"{res['tingkat']}: kondisi ini lebih rawan banjir daripada {res['lebih_tinggi_dari_persen_hari']}% hari "
              f"dalam catatan DAS ini tahun 1999-2026.")
        print(f"{reach[res['tingkat']]:.0%} hari banjir terpetakan di Indonesia mencapai tingkat ini.")

pick.observe(set_basin, "value")
for s in (r7, r30, sw):
    s.observe(show, "value")
display(W.VBox([pick, r7, r30, sw, out]))
set_basin()   # tampilkan hasil pertama sekarang (agar juga muncul ketika notebook dijalankan tanpa peramban)"""),
("2c728cb6", "md", r"""## 8. Menyimpan model terlatih

Menyimpan model ke folder data. Unduh dari penjelajah berkas di sebelah kiri jika ingin menyimpannya. Berkas data DAS untuk halaman web pendamping (`whatif_meta.json`) hanya ditulis oleh versi bahasa Inggris notebook ini, karena halaman web membaca nama metode dan nama tingkat dalam bahasa Inggris."""),
("c5a9e259", "code", r"""import joblib
joblib.dump(model, os.path.join(DATA_DIR, "whatif_model.joblib"))
print("tersimpan:", os.path.join(DATA_DIR, "whatif_model.joblib"))"""),
None,   # the web page's data file: its names are the English ones, so only the English notebook writes it
    ]


class _Shape(ast.NodeTransformer):
    # an f-string becomes the list of its expressions (with conversion and format), so its wording may differ
    def visit_JoinedStr(self, node):
        return ast.Tuple([self.visit(v) for v in node.values if isinstance(v, ast.FormattedValue)], ast.Load())

    def visit_FormattedValue(self, node):
        spec = ast.unparse(node.format_spec) if node.format_spec else ""
        spec = re.sub(r"\d+s'$", "s'", spec)        # a text column may be wider in one language
        return ast.Tuple([self.visit(node.value), ast.Name(f"{node.conversion}|{spec}", ast.Load())], ast.Load())


def _program(source):
    # (magics, shape of the code with every string literal blanked, the string literals in reading order)
    lines = source.splitlines()
    tree = _Shape().visit(ast.parse("\n".join(l for l in lines if not l.startswith("%"))))
    consts = [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    strings = [n.value for n in consts]
    for n in consts:
        n.value = ""
    return [l for l in lines if l.startswith("%")], ast.dump(tree), strings


def translate(english, data, show_strings=False):
    indonesian = cells_id(data)
    assert len(indonesian) == len(english), f"{len(english)} English cells, {len(indonesian)} entries in notebook_id.py"
    out, to_id, to_en, problems = [], {}, {}, []
    for k, (en, entry) in enumerate(zip(english, indonesian)):
        if entry is None:
            continue
        sha, kind, source = entry
        where = f"cell {k} ({en.source.splitlines()[0][:50]})"
        if {"md": "markdown", "code": "code"}[kind] != en.cell_type:
            problems.append(f"{where}: is a {en.cell_type} cell in English, {kind} in Indonesian")
            continue
        now = hashlib.sha1(en.source.encode()).hexdigest()[:8]
        if sha is not None and sha != now:
            problems.append(f"{where}: the English text changed; update the Indonesian cell, then set its hash to {now}")
        if kind == "code":
            (magic_a, shape_a, str_a), (magic_b, shape_b, str_b) = _program(en.source), _program(source)
            if (magic_a, shape_a) != (magic_b, shape_b):
                problems.append(f"{where}: the Indonesian code differs from the English by more than strings and comments")
                continue
            for a, b in zip(str_a, str_b):
                if to_id.setdefault(a, b) != b:
                    problems.append(f"{where}: {a!r} is translated as {to_id[a]!r} and as {b!r}")
                if to_en.setdefault(b, a) != a:
                    problems.append(f"{where}: {b!r} translates both {to_en[b]!r} and {a!r}")
        out.append((nbf.v4.new_markdown_cell if kind == "md" else nbf.v4.new_code_cell)(source))
    if problems:
        raise SystemExit("notebook_id.py does not match build_notebook.py:\n  " + "\n  ".join(problems))
    if show_strings:
        short = lambda s: s if len(s) < 90 else s[:60] + f"... ({len(s):,} characters)"
        print("string literals translated:")
        for a, b in to_id.items():
            if a != b:
                print(f"  {short(a)!r} -> {short(b)!r}")
        print("string literals left as they are (not the embedded data, which is long):")
        embedded = {s for en, entry in zip(english, indonesian) if entry and entry[0] is None for s in _program(en.source)[2]}
        print("  " + "  ".join(repr(short(a)) for a, b in to_id.items() if a == b and a not in embedded))
    return out
