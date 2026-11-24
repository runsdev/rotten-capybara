# Pertanyaan dan jawaban

Jawaban singkat atas pertanyaan yang paling mungkin muncul tentang Indonesia Flood What-If. Semua angka berasal dari notebook (`notebooks/indonesia_flood_whatif_id.ipynb`) atau dari skrip yang disebut. Rinciannya ada di `PLAN.md`.

## Model dan hasil uji

**Apa yang sebenarnya diprediksi?**
Peringkat, bukan peluang dan bukan peringatan. Untuk satu unit hidrologi dan satu hari, model memberi skor dari hujan 7 hari, hujan 30 hari, dan kelembapan tanah. Skor itu lalu dibandingkan dengan semua hari dalam catatan unit yang sama (1999–2026). "Sangat tinggi" berarti hari itu termasuk 1% hari paling basah menurut model di unit tersebut.

**Seberapa baik hasilnya?**

| Uji | Hari banjir | ROC AUC dalam unit | Dalam bulan kalender yang sama |
|---|---|---|---|
| Banjir terpetakan satelit, 2002–2016 | 416 | 0,787 (SK 95% 0,739–0,831) | 0,669 |
| Banjir yang diberitakan, 2002–2016 | 8.320 | 0,781 (0,744–0,812) | 0,731 |
| Banjir yang diberitakan, 2017–2026 | 50.091 | 0,765 (0,741–0,786) | 0,708 |

Nilai 0,5 setara tebakan acak. Indonesia tidak pernah dipakai untuk melatih model.

**Berapa bagian dari skor itu yang hanya musim?**
Skor yang hanya tahu tanggal (hujan 30 hari yang lazim untuk tanggal itu pada tahun-tahun lain) mendapat 0,757 pada uji satelit, dan model belum jelas lebih baik darinya (+0,030; selang −0,020 sampai +0,081). Pada catatan berita, kalender hanya mendapat 0,656 dan 0,663, dan model unggul 0,125 dan 0,101. Kolom terakhir tabel di atas menunjukkan kemampuan yang tersisa setelah musim disingkirkan.

**Apa nilai tambah machine learning-nya?**
Di Indonesia, tidak terukur. Tiga sinyal relatif yang dijumlahkan begitu saja (`rain_7d_rel + rain_30d_rel + soil_rel`) mendapat 0,784; 0,780; dan 0,765, sama dengan model terlatih. Di tingkat dunia model terlatih lebih baik: 0,815 berbanding 0,747 pada validasi silang dengan unit yang belum pernah dilihat. Kami melaporkan ini apa adanya. Artinya, untuk Indonesia tingkat kerawanan bisa dihitung dari tiga angka yang mudah dijelaskan.

**Sudah dicoba apa saja untuk menaikkan skor?**
Lima hal, dan masing-masing hanya menggeser skor sekitar 0,01 atau kurang:

| Percobaan | Hasil di Indonesia | Skrip |
|---|---|---|
| Debit sungai hasil model (GEOGLOWS) | tidak membantu | `scripts/geoglows_experiment.py` |
| Hujan 1 hari, 3 hari, dan hari terbasah; 1.000 putaran | +0,001 | `scripts/short_rain_experiment.py` |
| Dilatih hanya dengan 973 unit | sama | `scripts/geoglows_experiment.py` |
| Hujan pada sel 28 km di lokasi | −0,005 | `scripts/cell_experiment.py` |
| Model dilatih dengan 118.244 hari banjir yang diberitakan di Indonesia | +0,012 dan +0,005 | `scripts/cell_experiment.py --train` |

Aturan penerimaan ditetapkan sebelum tiap uji dijalankan, dan tidak ada yang lolos. Yang belum dicoba adalah data hujan yang lebih baik: ERA5 diketahui kurang menangkap hujan lebat tropis, sedangkan CHIRPS, IMERG, dan GSMaP berbasis satelit.

**Mengapa presisinya begitu kecil (0,37% pada tingkat Sangat tinggi)?**
Karena catatan satelit hanya memuat 416 hari banjir di antara 671.421 pasangan unit-hari. Model sempurna pun hanya akan mencapai 6,2%. Pada catatan berita sejak 2017, yang jauh lebih lengkap, presisi tingkat yang sama adalah 39%. Presisi mengikuti kelengkapan catatan, bukan mutu model, sehingga kami memakai ROC AUC untuk membandingkan.

**Apa arti persentase di situs?**
Persentase adalah bagian hari dalam catatan unit itu sendiri yang skornya lebih rendah: 85% berarti hanya 15% hari yang terlihat lebih rawan. Untuk memberi arti, `scripts/level_bands.py` menghitung seberapa sering banjir tercatat pada tiap rentang. Di bawah 70%, banjir tercatat hanya 0,38; 0,45; dan 0,65 kali sesering hari rata-rata unit yang sama (uji satelit, berita 2002–2016, berita 2017–2026), jadi rentang ini disebut zona tenang. Pada 80–95% angkanya 1,8 sampai 2,3 kali, dan pada 99% ke atas 3,2 sampai 6,3 kali. Tabel lengkapnya ada di bagian 5 `README.md`.

**Apakah "Biasa" berarti aman?**
Tidak. Sebanyak 46% hari banjir terpetakan jatuh pada hari bertingkat Biasa. Situs dan notebook mengatakan hal ini secara terang.

## Data dan label

**Mengapa banjir Jakarta 2007 dinilai "Biasa"?**
Unit yang memuat Jakarta luasnya 26.201 km², dari ujung barat Pulau Jawa sampai Cirebon, dan hujan rata-rata unit itu pada awal Februari 2007 tidak istimewa. Hujan pada sel 28 km di Jakarta sendiri berada di atas 99% hari. Karena itu situs kini menampilkan hujan 7 hari di lokasi di samping tingkat unit. Angka di notebook (64% untuk unit, 99% untuk sel) adalah nilai tertinggi dalam tiga hari sebelum dan sesudah 2 Februari; situs menilai satu tanggal saja, sehingga untuk 2 Februari 2007 situs menampilkan 41% dan 98%. Dari 21 banjir yang dikenal luas dan berada di unit yang diuji, model memberi Tinggi atau Sangat tinggi pada 11, Agak tinggi pada 8, dan Biasa pada 2 (Jakarta 2007 dan banjir bandang Garut 2016).

**Kalau begitu, mengapa tidak memakai sel 28 km saja?**
Sudah diuji, dan rata-ratanya tidak lebih baik: 0,789 dan 0,753 berbanding 0,795 dan 0,757 untuk skor unit, pada 132.920 hari banjir yang diberitakan di 1.257 sel. Rata-rata satu unit memang menghilangkan sebagian hujan lokal, tetapi juga meredam kesalahan ERA5 dalam menempatkan hujan tropis. Menggabungkan keduanya menaikkan skor 0,003 dan 0,004, paling besar di unit yang memuat Jakarta (0,011).

**Apakah unit itu DAS?**
Bukan DAS resmi. Unitnya adalah satuan HydroBASINS level 6 yang digabung dengan seluruh hulunya. Sebagian adalah daerah tangkapan satu sungai, sebagian lagi gabungan daerah tangkapan pesisir kecil. Luasnya 44 sampai 85.670 km² (median 6.254 km²); 44 dari 123 unit terdiri atas beberapa bagian terpisah. Karena itu kami menyebutnya "unit hidrologi", bukan DAS.

**Apa arti "hari banjir" pada catatan satelit?**
Untuk Indonesia, tanggalnya adalah hari mulainya kejadian menurut Dartmouth Flood Observatory, dan satu kejadian sering mencakup beberapa provinsi. Jadi 416 hari banjir itu berasal dari 38 tanggal, dan banjir yang dikenal luas bisa tidak tercatat: hanya satu dari 21 banjir pada tabel studi kasus yang ada dalam catatan satelit. Itulah alasan kami menambahkan uji kedua.

**Seberapa bisa dipercaya catatan berita?**
Groundsource disusun Google dari artikel berita dengan bantuan model bahasa. Menurut pemeriksaan penyusunnya, 60% kejadian benar baik lokasi maupun tanggalnya dan 82% cukup benar untuk dipakai. Jumlah laporan naik tajam dari tahun ke tahun dan lebih banyak tentang kota; di unit yang memuat Jakarta, 72% hari sejak 2017 tercatat sebagai hari banjir. Hasil dalam tahun yang sama tetap 0,76 sampai 0,77, jadi skor tidak terdongkrak oleh naiknya jumlah berita.

**Apakah ada kebocoran data?**
Unit yang menyentuh Indonesia tidak dipakai untuk melatih. Nilai relatif memakai catatan cuaca tiap unit (tanpa label). Panjang jendela 7 dan 30 hari dipilih ketika grafik hujan Indonesia ikut terlihat; pemeriksaan dengan validasi silang yang hanya memakai unit latih mengubah skor 0,003.

## Atlas dan produk

**Apa arti "84% lahan Indonesia di luar data pos duga air terbuka"?**
Jarak atribut (iklim, kemiringan, luas) tiap unit ke DAS berpos duga air terdekat melebihi jarak normal antar-DAS acuan. Angka itu bergantung pada ambang: 69% pada ambang 1,25 kali, 54% pada 1,5 kali, 29% pada 2 kali. Negara yang pos duga airnya kami buang dari data juga mendapat 67–88%. Jadi angka itu terutama mengatakan bahwa Indonesia tidak menyumbang satu pun pos duga air ke data terbuka, dan itu fakta: 0 dari 19.981.

**Bukankah Atlas dan What-If saling bertentangan?**
Atlas mengukur ketidakmiripan, bukan kegagalan model. Uji What-If menunjukkan sinyal basah-kering tetap berlaku lintas iklim: model yang dilatih hanya di luar daerah tropis sama baiknya di Indonesia (selisih −0,000; selang −0,014 sampai +0,012). Yang tidak bisa dipelajari tanpa pos duga air adalah debit dan besar banjir.

**Apa bedanya dengan layanan yang sudah ada?**
BMKG memberi peringatan hujan dan cuaca; InaRISK memetakan indeks bahaya yang tetap; PetaBencana menghimpun laporan warga secara langsung. Produk ini hanya memakai data terbuka, bisa dijalankan ulang oleh siapa pun dalam sekitar 4 menit, dan melaporkan hasil ujinya termasuk kelemahannya. Produk ini bukan layanan peringatan: dalam keadaan darurat ikuti BMKG dan BNPB.

**Apakah prakiraan sampai 9 hari ke depan sudah diuji?**
Belum. Untuk tanggal terbaru dan mendatang, situs memakai prakiraan ECMWF IFS. Masukan IFS memberi tingkat yang sama dengan masukan uji pada 78% hari (6 unit, 2018), tetapi kemampuan pada tiap jarak hari prakiraan tidak pernah diukur.

**Bisakah hasilnya diulang?**
Bisa. Notebook mengunduh sendiri datanya (533 MB) dan selesai dalam sekitar 4 menit tanpa GPU. Dua kali dijalankan dari folder kosong pada 22 November 2026, model yang dihasilkan memberi prediksi yang sama persis dengan model di repositori.
