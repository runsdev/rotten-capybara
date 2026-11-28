# Indonesia Flood What-If

Machine learning dengan data terbuka untuk menjawab satu pertanyaan: **seberapa rawan banjir sungai sebuah tempat di Indonesia pada tanggal tertentu, dibandingkan dengan hari-hari lain di tempat yang sama?**

- **Demo langsung:** https://indonesia-flood-whatif.pages.dev (cari tempat atau klik peta, pilih tanggal dari 1950 sampai sembilan hari ke depan)
- **Notebook utama, Bahasa Indonesia:** [`caravan/notebooks/indonesia_flood_whatif_id.ipynb`](caravan/notebooks/indonesia_flood_whatif_id.ipynb) ([buka di Google Colab](https://colab.research.google.com/github/runsdev/rotten-capybara/blob/main/caravan/notebooks/indonesia_flood_whatif_id.ipynb))
- **Halaman pendamping:** Indonesia Blind Spot Atlas (`caravan/product_a/`, juga di `/atlas/` pada situs)
- **Presentasi:** [`slides/indonesia-flood-whatif.pptx`](slides/indonesia-flood-whatif.pptx), dengan pratinjau PDF di folder yang sama

## Tim

| Nama | Perguruan tinggi | NIM | Email |
|---|---|---|---|
| Ahmad Dzulfikar | Telkom University | 102022300009 | julminus@student.telkomuniversity.ac.id |
| Harun | Universitas Gadjah Mada | 23/514148/TK/56466 | harun2004@mail.ugm.ac.id |

## Ringkasan

Banjir adalah bencana yang paling sering terjadi di Indonesia. Model banjir berbasis AI di tingkat dunia dilatih dengan data pos duga air (pengukur debit sungai) terbuka, dan Indonesia tidak menyumbang satu pun pos ke data itu (0 dari 19.981). Atlas kami menunjukkan bahwa 84% daratan Indonesia berada di luar jangkauan data tersebut pada ambang standar.

Karena itu kami membangun model yang tidak membutuhkan pos duga air. Model dilatih dengan **43.545 hari banjir yang terpetakan satelit di luar Indonesia**, lalu diuji di Indonesia pada dua catatan banjir yang tidak pernah dilihatnya: 416 hari banjir yang terpetakan satelit dan 58.411 hari banjir yang diberitakan media. Hasilnya berupa persentase: seberapa rawan banjir kondisi hari itu dibandingkan dengan semua hari dalam catatan unit hidrologi yang sama. [Bagian 5](#5-arti-persentase-skala-kerawanan) menjelaskan arti setiap rentang persentase.

## Pemenuhan ketentuan lomba

| No | Ketentuan | Jawaban singkat | Rincian |
|---|---|---|---|
| 1 | Solusi Machine Learning sesuai tema | Pengklasifikasi gradient boosting (`HistGradientBoostingClassifier`) yang menilai kerawanan banjir sungai dari hujan dan kelembapan tanah, dipakai di notebook dan di situs langsung | [Bagian 1](#1-solusi-machine-learning) |
| 2 | Memilih minimal satu SDGs | SDG 13.1 sebagai dasar utama, didukung 11.5, 6.5 dan 17.18 | [Bagian 2](#2-sdgs-yang-dipilih) |
| 3 | Data terbuka atau dikumpulkan sendiri, dengan sumber | Seluruh data adalah data terbuka (CC BY 4.0, ODbL atau domain publik). Setiap dataset dicantumkan sumber, DOI atau alamatnya, dan lisensinya | [Bagian 3](#3-dataset-dan-sumber-data) |
| 4 | Pengumpulan data, preprocessing, pembangunan model, evaluasi | Keempat tahap ada di notebook secara berurutan dan dapat dijalankan ulang dari awal dalam sekitar 4 menit | [Bagian 4](#4-alur-kerja-dari-data-sampai-evaluasi) |
| 5 | Hasil dikumpulkan sesuai jadwal | Seluruh hasil disiapkan untuk batas waktu 28 November 2026 | [Bagian 9](#9-jadwal-orisinalitas-dan-atribusi) |
| 6 | Framework atau bahasa bebas | Python 3.12 untuk data, model dan notebook; JavaScript untuk situs | [Bagian 7](#7-bahasa-framework-dan-library) |
| 7 | Library bebas | scikit-learn, NumPy, pandas, Shapely, Matplotlib dan lainnya; di situs Leaflet | [Bagian 7](#7-bahasa-framework-dan-library) |
| 8 | Menyerahkan source code dan dataset | Source code: notebook, skrip Python dan situs di repositori ini. Dataset: data turunan ada di repositori; data mentah diunduh otomatis oleh notebook dari DOI yang dicantumkan | [Bagian 8](#8-source-code-dan-dataset-yang-diserahkan) |
| 9 | Dikumpulkan sebelum batas waktu | Batas waktu 28 November 2026 | [Bagian 9](#9-jadwal-orisinalitas-dan-atribusi) |
| 10 | Karya orisinal tim, belum pernah dilombakan | Dikembangkan oleh tim untuk kompetisi ini dan belum pernah diikutsertakan pada kompetisi lain | [Bagian 9](#9-jadwal-orisinalitas-dan-atribusi) |
| 11 | Tanpa plagiarisme, manipulasi data, atau karya pihak lain tanpa atribusi | Semua dataset, library dan rujukan diberi atribusi beserta lisensinya. Aturan penerimaan setiap percobaan ditetapkan sebelum dijalankan, dan hasil yang kurang baik juga dilaporkan | [Bagian 9](#9-jadwal-orisinalitas-dan-atribusi) |

## 1. Solusi Machine Learning

Proyek ini menjawab satu pertanyaan. Untuk satu unit hidrologi pada satu hari, seberapa mirip kondisi cuacanya dengan kondisi ketika banjir sungai terjadi? Pertanyaan itu kami rumuskan sebagai **klasifikasi biner**, yaitu membedakan hari banjir dari hari yang bukan hari banjir.

**Model.** `HistGradientBoostingClassifier` dari scikit-learn (300 iterasi, laju belajar 0,05, paling banyak 31 daun) dengan **batasan monoton**: hujan yang lebih banyak atau tanah yang lebih basah tidak pernah menurunkan skor.

Model membaca 12 fitur, yang terbagi dalam tiga kelompok berikut.
- Hujan 7 hari dan 30 hari terakhir, serta kelembapan tanah lapisan atas (0–7 cm), dari ERA5-Land.
- Ketiga besaran itu juga dihitung relatif terhadap catatan unit itu sendiri. Hujan dibagi dengan persentil ke-99 unit, dan kelembapan tanah diskalakan antara persentil ke-1 dan ke-99 unit.
- Luas unit dalam bentuk log, ditambah lima atribut HydroATLAS, yaitu curah hujan tahunan, indeks kekeringan, kemiringan, ketinggian dan suhu.

Model dilatih dengan 43.545 hari banjir dari DELUGE yang semuanya terjadi di luar Indonesia. Unit yang bersinggungan dengan wilayah Indonesia sengaja tidak dipakai untuk melatih. Untuk setiap banjir, kami mengambil 10 hari dari **unit yang sama** sebagai contoh negatif, dan setiap hari itu berjarak paling sedikit 10 hari dari banjir mana pun. Dengan cara ini model tidak bisa belajar di mana satelit kebetulan memotret.

Skor model kemudian dibandingkan dengan semua hari dalam catatan unit yang sama. Di notebook catatan itu mencakup tahun 1999 sampai 2026. Di situs catatannya mencakup 1999 sampai 2021 dan diambil dari arsip Open-Meteo, sumber yang sama dengan cuaca langsungnya. Hasil akhirnya adalah persentase hari yang skornya lebih rendah. Persentase itu dibagi menjadi empat tingkat, yaitu Biasa, Agak tinggi, Tinggi dan Sangat tinggi ([Bagian 5](#5-arti-persentase-skala-kerawanan)).

Produk yang kami hasilkan tercantum pada tabel berikut.

| Produk | Isi | Berkas |
|---|---|---|
| Notebook Flood What-If | Mengunduh data, melatih model, menguji di Indonesia dengan dua catatan banjir, membandingkan dengan skor tanpa pelatihan, lalu siap menerima masukan skenario | `caravan/notebooks/indonesia_flood_whatif_id.ipynb` (versi Inggris: `indonesia_flood_whatif.ipynb`) |
| Situs langsung | Model yang sama dengan cuaca langsung dari Open-Meteo untuk 230 unit hidrologi; menampilkan persentase dan artinya, hujan lokal, pintasan ke 21 banjir terkenal, dan penggeser skenario | `caravan/site/` |
| Indonesia Blind Spot Atlas | Seberapa jauh setiap unit level 9 di Indonesia (6.701 unit) dari data pos duga air terbuka | `caravan/product_a/` |
| Notebook EDA | Analisis data eksploratif dari tiga dataset (berbahasa Inggris) | `caravan/notebooks/indonesia_flood_eda.ipynb` |

## 2. SDGs yang dipilih

| Target | Bunyi singkat | Hubungannya dengan proyek |
|---|---|---|
| **13.1 (utama)** | Memperkuat ketahanan dan kapasitas adaptasi terhadap bahaya terkait iklim dan bencana alam | Menilai seberapa rawan banjir kondisi hujan dan tanah di setiap unit hidrologi, untuk tanggal lampau maupun sampai sembilan hari ke depan |
| 11.5 | Mengurangi korban jiwa dan kerugian akibat bencana, termasuk bencana terkait air | Membantu melihat kapan dan di mana kondisi rawan banjir, termasuk di unit yang memuat kota-kota besar |
| 6.5 | Pengelolaan sumber daya air terpadu | Analisis memakai satuan daerah tangkapan air (unit hidrologi), bukan batas administrasi |
| 17.18 | Meningkatkan ketersediaan data yang berkualitas, tepat waktu dan andal | Atlas menunjukkan kesenjangan data pos duga air Indonesia; seluruh proyek hanya memakai data terbuka dan membagikan data turunannya |

## 3. Dataset dan sumber data

Semua data adalah data terbuka. Tidak ada data yang diminta secara khusus dan tidak ada data pribadi.

| Dataset | Dipakai untuk | Sumber | Lisensi |
|---|---|---|---|
| DELUGE | Hari banjir terpetakan satelit, unit hidrologi, dan cuaca harian ERA5-Land per unit (1999–2026): data latih dan uji pertama | [Zenodo 23733318](https://zenodo.org/records/23733318) | CC BY 4.0; peta banjir sumbernya (Global Flood Database, UNOSAT, WorldFloods) mengikuti ketentuan penyedianya |
| Groundsource (Mayo dkk., Google, 2026) | Hari banjir yang diberitakan media: uji kedua | [Zenodo 18647054](https://zenodo.org/records/18647054) | CC BY 4.0 |
| HydroATLAS BasinATLAS v1.0 / HydroBASINS | Batas unit dan atributnya (iklim, kemiringan, ketinggian) | [hydrosheds.org](https://www.hydrosheds.org/hydroatlas) | CC BY 4.0 |
| Open-Meteo (ERA5, ERA5-Land, ECMWF IFS) | Cuaca langsung di situs, catatan acuan tiap unit, dan hujan lokal sel 28 km | [open-meteo.com](https://open-meteo.com/) | CC BY 4.0; API gratis untuk penggunaan non-komersial |
| Natural Earth | Batas negara dan provinsi | [naturalearthdata.com](https://www.naturalearthdata.com/) | Domain publik |
| Caravan v1.6 dan GRDC-Caravan v0.6 | Lokasi dan atribut pos duga air terbuka di dunia (Atlas) | [Zenodo 15530022](https://zenodo.org/records/15530022), [Zenodo 15349031](https://zenodo.org/records/15349031) | CC BY 4.0 (bagian LamaH CC BY-SA 4.0, bagian CAMELS-GB OGL v3; GRDC-Caravan dengan ketentuan per negara) |
| WorldPop 2020 | Jumlah penduduk per unit (Atlas) | [worldpop.org](https://www.worldpop.org/) | CC BY 4.0 |
| GEOGLOWS v2 | Debit sungai hasil model, hanya untuk satu percobaan; tidak didistribusikan ulang | [geoglows.org](https://geoglows.org/) | CC BY 4.0 (jaringan sungai TDX-Hydro CC BY-SA 4.0) |
| OpenStreetMap | Peta dasar di situs | [openstreetmap.org](https://www.openstreetmap.org/copyright) | ODbL |

Data turunan dari sumber GRDC-Caravan untuk Brasil, Republik Ceko, Belgia, Afrika Selatan, Namibia dan Liberia tidak boleh didistribusikan ulang, dan memang tidak disimpan di sini.

## 4. Alur kerja: dari data sampai evaluasi

Keempat tahap ada di notebook (`indonesia_flood_whatif_id.ipynb`) secara berurutan.

### 4.1 Pengumpulan data
- Notebook mengunduh sendiri hanya bagian DELUGE yang dibutuhkan (533 MB dari arsip Zenodo, lewat permintaan rentang byte) serta batas negara Natural Earth.
- Kutipan Groundsource untuk 123 unit uji disimpan di dalam notebook (satu bit per unit dan hari). Kutipan itu dibuat oleh `caravan/scripts/groundsource_extract.py` dari berkas aslinya.
- Situs mengambil cuaca dari Open-Meteo langsung dari peramban pengunjung, tanpa kunci dan tanpa server.

### 4.2 Preprocessing
- Nilai hujan negatif kecil dari ERA5-Land (artefak) dijadikan nol. Di situs, nilai yang hilang dianggap galat dan tidak pernah dibaca sebagai nol hujan.
- Hujan 7 dan 30 hari dihitung untuk setiap unit dan hari, lalu dibuat relatif terhadap catatan unit sendiri (persentil ke-99 hujan; persentil ke-1 dan ke-99 kelembapan tanah).
- Unit yang bersinggungan dengan wilayah Indonesia (menurut batas Natural Earth) dikeluarkan dari data latih.
- Label: hari banjir dari DELUGE; contoh negatif dari unit yang sama dengan jarak paling sedikit 10 hari dari banjir. Pada uji satelit, hari bukan banjir dalam ±3 hari dari tanggal banjir dikeluarkan karena tanggalnya tidak pasti.
- Label berita: kejadian Groundsource yang titiknya berada di unit uji, masing-masing dibatasi 7 hari sejak awal kejadian.

### 4.3 Pembangunan model
- Pelatihan pada 43.545 hari banjir di luar Indonesia ([Bagian 1](#1-solusi-machine-learning)); model yang dihasilkan identik setiap kali notebook dijalankan ulang.
- Validasi silang 5 lipatan yang dibagi per unit, pada data latih di seluruh dunia: ROC AUC **0,815 ± 0,004**, berbanding 0,747 untuk tiga sinyal yang dijumlahkan tanpa pelatihan.
- Empat model pembanding (hanya di luar daerah tropis, hanya tropis, tanpa Asia Tenggara, tanpa tahun 2022) memberi hasil yang sama di Indonesia dalam batas galat.

### 4.4 Evaluasi
Ukuran utamanya ROC AUC dalam unit: peluang hari banjir mendapat skor lebih tinggi daripada hari bukan banjir di unit yang sama (0,5 = tebakan acak). Indonesia tidak pernah dipakai untuk melatih.

| Uji di Indonesia | Hari banjir | Model | Tiga sinyal dijumlahkan, tanpa pelatihan | Hanya kalender (musim) | Model, dalam bulan kalender yang sama |
|---|---|---|---|---|---|
| Banjir terpetakan satelit, 2002–2016 | 416 | **0,787** (SK 95% 0,739–0,831) | 0,784 | 0,757 | 0,669 |
| Banjir yang diberitakan, 2002–2016 | 8.320 | **0,781** (0,744–0,812) | 0,780 | 0,656 | 0,731 |
| Banjir yang diberitakan, 2017–2026 | 50.091 | **0,765** (0,741–0,786) | 0,765 | 0,663 | 0,708 |

Yang kami simpulkan, termasuk yang kurang menguntungkan:
- Model memeringkat hari banjir di Indonesia jauh di atas tebakan acak, pada dua catatan banjir yang hampir tidak beririsan.
- Sebagian kemampuan itu berasal dari musim. Pada uji satelit, model belum jelas lebih baik daripada skor kalender (+0,030; selang −0,020 sampai +0,081). Pada uji berita model jelas lebih baik (+0,125 dan +0,101).
- Di Indonesia, model terlatih sama baiknya dengan tiga sinyal masukan yang dijumlahkan begitu saja. Di tingkat dunia model terlatih lebih baik (0,815 berbanding 0,747).
- Dari 21 banjir terkenal yang berada di unit yang diuji, model memberi Tinggi atau Sangat tinggi pada 11, Agak tinggi pada 8, dan Biasa pada 2 (Jakarta Februari 2007 dan banjir bandang Garut 2016). Model kuat untuk hujan luas berhari-hari (Kalimantan Selatan 2021, Siklon Senyar 2025) dan lemah untuk hujan lokal di unit yang luas.
- Uji pada grid 28 km: menilai sel tempat banjir dilaporkan, bukan seluruh unit, tidak lebih baik (0,789 dan 0,753 berbanding 0,795 dan 0,757). Model yang dilatih dengan 118.244 hari banjir berita di Indonesia hanya menambah 0,012 dan 0,005. Aturan penerimaan ditetapkan sebelum uji dijalankan, dan keduanya tidak lolos.

Rincian, selang kepercayaan dan semua percobaan ada di notebook, di `caravan/PLAN.md` (berbahasa Inggris) dan di [`caravan/FAQ.md`](caravan/FAQ.md) (tanya jawab berbahasa Indonesia).

## 5. Arti persentase: skala kerawanan

Persentase membandingkan satu hari dengan semua hari dalam catatan acuan unit hidrologi yang sama, yaitu tahun 1999 sampai 2026 di notebook dan 1999 sampai 2021 di situs. Hasil 85% berarti hanya 15% hari dalam catatan unit itu yang terlihat lebih rawan banjir. Angka ini adalah **peringkat, bukan peluang banjir**, dan juga bukan peringatan resmi.

Skala ini berlaku untuk 230 dari 231 unit hidrologi level 6 di Indonesia, untuk tanggal sejak 1950 sampai sembilan hari ke depan. Yang dinilai adalah kondisi hujan dan tanah rata-rata seluruh unit, bukan satu jalan atau satu kampung. Unit-unit yang diuji, sebanyak 123, berukuran 44 sampai 85.670 km² dengan median 6.254 km². Model tidak mengetahui drainase, bendungan, pasang laut atau ukuran sungai.

Untuk memberi arti pada setiap rentang, kami menghitung seberapa sering banjir benar-benar tercatat pada rentang itu dalam tiga uji di Indonesia. Perhitungannya ada di `caravan/scripts/level_bands.py`, dan hasilnya disimpan di `caravan/data/product_b/level_bands.json`. Angka "kali" membandingkan dengan hari rata-rata di unit yang sama. Jadi 1× berarti sama seringnya, dan 2× berarti dua kali lebih sering.

| Persentase | Tingkat | Arti | Banjir tercatat, dibanding hari rata-rata (satelit · berita 2002–2016 · berita 2017–2026) | Bagian hari banjir satelit yang jatuh di sini |
|---|---|---|---|---|
| **di bawah 70%** | Biasa (zona tenang) | Hari seperti ini umum. Banjir tercatat **lebih jarang daripada biasanya**, tetapi tetap mungkin, terutama karena hujan lokal di unit yang luas | 0,38× · 0,45× · 0,65× | 26% |
| **70–80%** | Biasa | Sedikit lebih basah daripada kebanyakan hari | 1,92× · 1,34× · 1,39× | 19% |
| **80–95%** | Agak tinggi | Hujan atau tanah lebih basah daripada biasanya; 20% hari teratas unit | 2,34× · 2,16× · 1,81× | 35% |
| **95–99%** | Tinggi | Termasuk 5% hari paling rawan dalam catatan unit | 3,31× · 4,03× · 2,50× | 13% |
| **99% ke atas** | Sangat tinggi | Termasuk 1% hari paling rawan; banjir besar karena hujan luas berhari-hari ada di sini | 6,01× · 6,33× · 3,15× | 6% |

- Persentase di bawah 70% dapat dianggap kondisi tenang, karena pada ketiga uji banjir tercatat hanya 0,4 sampai 0,65 kali sesering hari rata-rata. Namun tenang tidak sama dengan aman. Sebanyak 26% hari banjir satelit, serta 32% dan 46% hari banjir berita, tetap terjadi di bawah 70%.
- Mulai 70%, banjir lebih sering daripada rata-rata, dan makin tinggi persentasenya makin sering. Pada 99% ke atas, banjir tercatat 3 sampai 6 kali lebih sering.
- Angka untuk berita 2017 sampai 2026 lebih kecil karena catatannya padat. Banjir tercatat pada 12% dari semua unit-hari, sehingga ruang di atas rata-rata lebih sempit.
- Batas 80%, 95% dan 99% adalah batas tingkat yang diuji di notebook. Batas 70% hanya membagi tingkat Biasa menjadi dua dan tidak mengubah hasil uji mana pun.
- Dalam keadaan darurat, ikuti BMKG dan BNPB.

## 6. Cara menjalankan

**Notebook di Google Colab (disarankan).** Unggah `caravan/notebooks/indonesia_flood_whatif_id.ipynb` (File → Upload notebook), lalu pilih Runtime → Run all. Notebook mengunduh datanya sendiri dan selesai dalam sekitar 4 menit tanpa GPU. Salinan `*_executed.ipynb` sudah berisi seluruh keluarannya.

**Notebook di komputer sendiri.**
```bash
python -m venv .venv
.venv/bin/pip install numpy pandas scikit-learn shapely numcodecs pyarrow matplotlib ipywidgets joblib jupyter
.venv/bin/jupyter notebook caravan/notebooks/indonesia_flood_whatif_id.ipynb
```

**Situs di komputer sendiri.**
```bash
cd caravan/site
python -m http.server 8000      # lalu buka http://localhost:8000
node ../tests/whatif.test.mjs   # memeriksa logika situs terhadap hasil Python
```

**Membangun ulang data situs.** Dari folder `caravan/`, setelah notebook mengunduh datanya: `WHATIF_DATA=<folder data notebook> python scripts/level_bands.py`, lalu `python scripts/site_summary.py`. Perintah lainnya ada di bagian "How to Run" pada `caravan/PLAN.md`.

## 7. Bahasa, framework dan library

| Bagian | Bahasa | Library utama |
|---|---|---|
| Notebook dan skrip | Python 3.12 | scikit-learn 1.6 (model, validasi silang, metrik), NumPy, pandas, Shapely (geometri unit), numcodecs dan PyArrow (membaca data), Matplotlib (grafik), ipywidgets (masukan skenario), joblib (menyimpan model), nbformat |
| Percobaan tambahan | Python 3.12 | omfiles dan s3fs (arsip Open-Meteo), PyArrow |
| Situs | JavaScript, tanpa framework dan tanpa server | Leaflet 1.9.4 (peta), Open-Meteo API (cuaca) |
| Presentasi | JavaScript (Node.js) | PptxGenJS |

Model di situs adalah ekspor pohon keputusan yang sama dari scikit-learn ke JSON (`caravan/scripts/export_whatif_model.py`). Skornya sama dengan scikit-learn sampai selisih 3×10⁻⁷, dan hal ini diperiksa oleh `caravan/tests/whatif.test.mjs`.

## 8. Source code dan dataset yang diserahkan

**Source code** (semuanya di repositori ini):
- `caravan/notebooks/`: notebook Flood What-If (Bahasa Indonesia dan Inggris, kosong dan sudah dijalankan) serta notebook EDA
- `caravan/scripts/`: skrip Python untuk mengunduh, mengaudit, menilai, menguji dan membangun halaman
- `caravan/site/`: situs langsung (HTML dan JavaScript); `caravan/tests/`: pengujiannya
- `slides/`: skrip yang membangun presentasi

**Dataset:**
- **Data turunan di repositori** (`caravan/data/product_a/`, `caravan/data/product_b/`, `caravan/site/data/`): model terlatih (`whatif_model.joblib`, `whatif_model.json`), hasil uji (`whatif_meta.json`, `cell_test.json`, `level_bands.json`), label banjir berita yang dipakai uji (`groundsource_idn.json`), daftar banjir terkenal beserta sumbernya (`known_floods.json`), batas dan catatan acuan 230 unit untuk situs (`basins.geojson`, `basins.json`), kuantil hujan 7 hari untuk 3.082 sel (`cells.json`), dan data Atlas (`caravan/data/product_a/`).
- **Data mentah** tidak disimpan di repositori karena ukurannya (lebih dari 1 GB). Notebook dan skrip mengunduhnya sendiri dari sumber resmi pada [Bagian 3](#3-dataset-dan-sumber-data), sehingga setiap angka dapat diulang dari awal.

## 9. Jadwal, orisinalitas dan atribusi

Seluruh berkas disiapkan untuk dikumpulkan sebelum batas waktu 28 November 2026. Karya ini dikembangkan oleh tim di atas khusus untuk kompetisi ini dan belum pernah diikutsertakan pada kompetisi lain.

Sumber dan lisensi setiap dataset tercantum di [Bagian 3](#3-dataset-dan-sumber-data), dan setiap library di [Bagian 7](#7-bahasa-framework-dan-library). Tanggal banjir terkenal berasal dari laporan resmi dan kemanusiaan, dan tautannya ada di `caravan/data/product_b/known_floods.json` serta `research_notes/judge_review_sources.md`. Pustaka audit data `data-analytics-skills/` adalah karya pihak lain ([nimrodfisher/data-analytics-skills](https://github.com/nimrodfisher/data-analytics-skills)) yang kami pakai untuk memeriksa mutu data. Pustaka itu tidak disertakan di repositori ini. Untuk menjalankan `caravan/scripts/run_skills.sh`, klon pustaka tersebut ke folder `data-analytics-skills/`.

Kami tidak memanipulasi data, dan Indonesia tidak dipakai untuk melatih model. Setiap percobaan tambahan punya aturan penerimaan yang ditetapkan sebelum dijalankan, dan hasil yang tidak lolos tetap dilaporkan. Hasil yang kurang menguntungkan juga ditulis terang di notebook, di situs dan di README ini. Contohnya, model tidak lebih baik daripada tiga sinyal yang dijumlahkan, dan belum jelas lebih baik daripada musim pada uji satelit.

## 10. Batasan

- Hasilnya peringkat, bukan peluang dan bukan peringatan. Produk ini bukan layanan peringatan banjir.
- Unit hidrologi bisa sangat luas (unit yang memuat Jakarta 26.201 km²), sehingga hujan lokal bisa tersembunyi. Situs menampilkan hujan 7 hari pada sel 28 km di samping hasil unit untuk menutup sebagian celah ini.
- ERA5 diketahui kurang menangkap hujan lebat tropis. Data hujan satelit (CHIRPS, IMERG, GSMaP) belum diuji.
- Kemampuan untuk tanggal sampai sembilan hari ke depan (prakiraan ECMWF IFS) belum pernah diuji.

## 11. Struktur repositori

- `caravan/notebooks/`: notebook ([Bagian 8](#8-source-code-dan-dataset-yang-diserahkan))
- `caravan/site/`: situs langsung; `caravan/tests/`: pengujian situs
- `caravan/product_a/`, `caravan/product_b/`: halaman Atlas dan halaman What-If versi mandiri (berkas `.html` dapat dibuka langsung di peramban)
- `caravan/scripts/`: skrip unduh, audit, penilaian dan pembangunan halaman; uji grid 28 km adalah `cell_events.py`, `cell_history.py`, `cell_experiment.py` dan `build_cells.py`; arti persentase dihitung oleh `level_bands.py`
- `caravan/data/`: data turunan kecil yang dipakai halaman dan notebook
- `caravan/PLAN.md`: catatan lengkap semua yang dibangun, setiap angka yang diverifikasi, dan perintah untuk membangun ulang (berbahasa Inggris)
- `caravan/FAQ.md`: tanya jawab singkat berbahasa Indonesia
- `slides/`: presentasi berbahasa Indonesia dan skrip pembangunnya
- `reports/`, `research_notes/`: riset latar belakang dan sumbernya
