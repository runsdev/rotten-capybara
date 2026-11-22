// Builds the competition deck:  npm install && node build.js
//   indonesia-flood-whatif.pptx   the editable deck (theme, layouts, title placeholders, sections, speaker notes)
//   indonesia-flood-whatif.pdf    the same slides drawn as HTML and printed by Chrome (not exported from PowerPoint)
// Every slide is described once, as boxes in inches, and drawn twice: with pptxgenjs and as HTML. The HTML copy is
// also how the layout is checked on a machine without PowerPoint or LibreOffice: Chrome reports any text box whose
// text does not fit. Charts and screenshots come from charts.py and shots.js; the numbers come from caravan/FAQ.md
// and the executed notebook.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");

const OUT = path.join(__dirname, "indonesia-flood-whatif");
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const THEME = { name: "Flood What-If", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "101417", lt1: "FFFFFF", dk2: "10283A", lt2: "EEF2F5", accent1: "2A78D6", accent2: "EB6834", accent3: "D03B3B",
            accent4: "FAB219", accent5: "8A63D2", accent6: "5C666B", hlink: "2A78D6", folHlink: "5C666B" } };
const LEVEL = { "Biasa": ["C3C2B7", "dk1"], "Agak tinggi": ["accent4", "dk1"], "Tinggi": ["EC835A", "dk1"], "Sangat tinggi": ["accent3", "lt1"] };
const W = 13.333, H = 7.5, M = 0.6, CW = W - 2 * M;

// ---------- the slides, as data ----------
const slides = [];
const S = (layout, section, title, notes) => { const s = { layout, section, title, notes, els: [] }; slides.push(s); return s; };
const nb = t => (typeof t === "string" ? t.replace(/(\d) (km²|km|mm|MB)/g, "$1 $2") : Array.isArray(t) ? t.map(nb) : { ...t, text: nb(t.text) });  // a number never parts from its unit
const T = (s, text, o) => s.els.push({ t: "text", text: nb(text), ...o });
const R = (s, o) => s.els.push({ t: "rect", ...o });
const I = (s, file, alt, o) => s.els.push({ t: "img", file, alt, ...o });
const TB = (s, rows, o) => s.els.push({ t: "table", rows: rows.map(nb), ...o });
const chip = (s, name, x, y, w, label) => { R(s, { x, y, w, h: 0.44, fill: LEVEL[name][0], radius: 0.22 });
  T(s, label || name, { x, y, w, h: 0.44, size: 14, bold: true, color: LEVEL[name][1], align: "center", valign: "middle" }); };
const stat = (s, x, y, w, h, value, label, color = "accent1", size = 60) => { R(s, { x, y, w, h, fill: "lt2", radius: 0.14 });
  T(s, value, { x: x + 0.3, y: y + 0.25, w: w - 0.6, h: size / 72 * 1.25, size, bold: true, color, font: "head" });
  T(s, label, { x: x + 0.3, y: y + 0.4 + size / 72 * 1.25, w: w - 0.6, h: h - 0.6 - size / 72 * 1.25, size: 15 }); };
const card = (s, x, y, w, h, head, body, fill = "lt2", color = "dk1", headH = 0.45) => { R(s, { x, y, w, h, fill, radius: 0.14 });
  T(s, head, { x: x + 0.3, y: y + 0.25, w: w - 0.6, h: headH, size: 18, bold: true, color });
  T(s, body, { x: x + 0.3, y: y + 0.35 + headH, w: w - 0.6, h: h - 0.55 - headH, size: 14.5, color }); };

let s = S("JUDUL", "Pembuka", "Indonesia Flood What-If",
  "Perkenalkan tim dan lombanya. Indonesia Flood What-If menjawab satu pertanyaan: seberapa rawan banjir sebuah wilayah sungai pada suatu hari, dibandingkan dengan hari-hari lain di wilayah yang sama. Semuanya dibangun dari data terbuka, dan kami akan menunjukkan hasil uji beserta kelemahannya.");
T(s, "INDONESIA  ·  BANJIR SUNGAI  ·  DATA TERBUKA", { x: M, y: 0.6, w: 6.6, h: 0.35, size: 13, color: "9EC5F4", spacing: 2 });
T(s, "Seberapa rawan banjir sebuah wilayah sungai pada suatu hari? Model data terbuka yang diuji pada banjir Indonesia dan melaporkan batasannya sendiri.", { x: M, y: 3.0, w: 6.3, h: 1.45, size: 20, color: "lt1" });
chip(s, "Biasa", M, 4.7, 1.05); chip(s, "Agak tinggi", 1.8, 4.7, 1.55); chip(s, "Tinggi", 3.5, 4.7, 1.1); chip(s, "Sangat tinggi", 4.75, 4.7, 1.75);
T(s, "[Nama tim]  ·  [Nama lomba]", { x: M, y: 5.55, w: 6.6, h: 0.4, size: 18, bold: true, color: "lt1" });
T(s, "SDG 6.5  ·  11.5  ·  13.1  ·  17.18", { x: M, y: 6.0, w: 6.6, h: 0.35, size: 14, color: "9EC5F4" });
T(s, "Demo: indonesia-flood-whatif.pages.dev\nRepositori: github.com/runsdev/rotten-capybara", { x: M, y: 6.4, w: 6.6, h: 0.6, size: 13, color: "lt1" });
R(s, { x: 7.35, y: 1.25, w: 5.4, h: 4.55, fill: "lt1", radius: 0.14 });
I(s, "atlas-peta.png", "Peta unit hidrologi Indonesia yang diwarnai menurut jaraknya dari data pos duga air terbuka", { x: 7.5, y: 1.4, w: 5.1, h: 3.5 });
T(s, "Tiap unit hidrologi Indonesia, diwarnai menurut jaraknya dari data pos duga air terbuka", { x: 7.6, y: 4.98, w: 4.9, h: 0.65, size: 12.5, color: "accent6" });

s = S("ISI", "Masalah", "Indonesia tidak punya satu pun pos duga air dalam data terbuka yang melatih AI banjir",
  "Model prakiraan banjir global belajar dari pos duga air yang datanya dibagikan secara terbuka. Dari 19.981 DAS berpos duga air di dua kumpulan data terbuka terbesar, tidak satu pun berada di Indonesia, dan hanya sekitar 6% berada di daerah tropis. Data debit Indonesia sendiri tidak berlisensi terbuka, jadi kami mencari jalan yang hanya memakai data terbuka.");
const w3 = (CW - 0.6) / 3;
stat(s, M, 2.0, w3, 3.35, "0", "unit Indonesia di antara 19.981 DAS berpos duga air dalam dua kumpulan data terbuka (Caravan dan GRDC-Caravan)", "accent2", 66);
stat(s, M + w3 + 0.3, 2.0, w3, 3.35, "6%", "DAS berpos duga air dalam data itu yang berada di daerah tropis", "accent1", 66);
stat(s, M + 2 * (w3 + 0.3), 2.0, w3, 3.35, "99,7%", "DAS acuan yang hujan tahunannya lebih rendah daripada unit Indonesia pada umumnya (median 2.721 mm berbanding 931 mm)", "accent1", 66);
T(s, "Data debit sungai Indonesia tidak berlisensi terbuka, sehingga model banjir global paling sedikit teruji justru di wilayah seperti ini.", { x: M, y: 5.75, w: CW, h: 0.9, size: 18 });

s = S("ISI", "Masalah", "84% lahan Indonesia berada di luar data itu, dan angkanya bergantung pada ambang",
  "Atlas mengukur seberapa jauh tiap unit Indonesia dari DAS berpos duga air yang paling mirip. Pada ambang baku hasilnya 84% lahan, tetapi kami tidak membiarkan angka itu berdiri sendiri: pada ambang 1,5 kali hasilnya 54%, dan negara yang pos duga airnya kami buang dari data juga mendapat 67 sampai 88%. Jadi angka ini terutama mengatakan bahwa Indonesia tidak menyumbang pos duga air ke data terbuka.");
I(s, "atlas-peta.png", "Peta Atlas: makin gelap, makin jauh dari data pos duga air terbuka", { x: M, y: 1.95, w: 6.5, h: 4.4 });
T(s, "Makin gelap warnanya, makin jauh unit itu dari DAS berpos duga air yang paling mirip (6.701 unit level 9).", { x: M, y: 6.42, w: 6.5, h: 0.5, size: 12.5, color: "accent6" });
T(s, "84%", { x: 7.5, y: 1.85, w: 5.2, h: 1.2, size: 72, bold: true, color: "accent1", font: "head" });
T(s, "lahan Indonesia berada di luar data pos duga air terbuka, pada ambang baku", { x: 7.5, y: 3.1, w: 5.2, h: 0.7, size: 16 });
T(s, "Bila ambang dilonggarkan", { x: 7.5, y: 3.92, w: 5.2, h: 0.3, size: 13, color: "accent6" });
[["1,25×", "69%"], ["1,5×", "54%"], ["2×", "29%"]].forEach(([a, b], k) => { const x = 7.5 + k * 1.75;
  R(s, { x, y: 4.28, w: 1.6, h: 0.95, fill: "lt2", radius: 0.12 });
  T(s, [{ text: a + "  ", size: 13, color: "accent6" }, { text: b, size: 24, bold: true }], { x, y: 4.28, w: 1.6, h: 0.95, size: 24, align: "center", valign: "middle" }); });
T(s, "Negara yang pos duga airnya kami buang dari data juga mendapat 67–88%. Jadi angka ini terutama mengatakan satu hal: Indonesia tidak menyumbang satu pun pos duga air ke data terbuka.", { x: 7.5, y: 5.45, w: 5.2, h: 1.45, size: 15 });

s = S("ISI", "Pendekatan", "Gagasannya: belajar kapan sebuah wilayah luar biasa basah dari banjir di negara lain",
  "Kami tidak punya data debit, jadi kami bertanya hal yang lebih sederhana: apakah hari ini luar biasa basah bagi wilayah ini. Model belajar dari banjir yang terpetakan satelit di luar Indonesia, dengan contoh tidak banjir dari unit yang sama, sehingga yang dipelajari adalah kapan banjir terjadi. Keluarannya peringkat di antara hari-hari unit itu sendiri, lalu diberi empat tingkat kerawanan.");
[["Masukan", "Hujan 7 hari, hujan 30 hari, dan kelembapan tanah lapisan atas untuk tiap unit dan hari (ERA5-Land)"],
 ["Relatif terhadap unitnya", "Tiap nilai dibandingkan dengan catatan unit itu sendiri, 1999–2026"],
 ["Model", "Gradient boosting dengan kendala monoton, dilatih dengan 43.545 hari banjir di 10.991 unit di luar Indonesia"],
 ["Peringkat, lalu tingkat", "Skor hari itu diperingkat di antara semua hari unit yang sama"]].forEach(([head, body], k) => {
  const x = M + k * 3.15;
  card(s, x, 2.0, 2.65, 2.85, head, body, k === 2 ? "dk2" : "lt2", k === 2 ? "lt1" : "dk1", 0.8);
  if (k < 3) T(s, "→", { x: x + 2.65, y: 2.0, w: 0.5, h: 2.85, size: 28, color: "accent6", align: "center", valign: "middle" }); });
chip(s, "Sangat tinggi", M, 5.1, 2.85, "1% teratas: Sangat tinggi"); chip(s, "Tinggi", M + 3.09, 5.1, 2.85, "5% teratas: Tinggi");
chip(s, "Agak tinggi", M + 6.18, 5.1, 2.85, "20% teratas: Agak tinggi"); chip(s, "Biasa", M + 9.27, 5.1, 2.86, "selebihnya: Biasa");
T(s, "Contoh \"tidak banjir\" diambil dari hari lain di unit yang sama. Dengan begitu model belajar kapan banjir terjadi, bukan di mana satelit memotret.", { x: M, y: 5.85, w: CW, h: 0.9, size: 16 });

s = S("ISI", "Pendekatan", "Semua masukan adalah data terbuka yang bisa diunduh siapa pun",
  "Tidak ada data yang kami minta secara khusus. Label banjir berasal dari DELUGE dan Groundsource, cuaca dari ERA5-Land dan Open-Meteo, batas unit dari HydroBASINS. Semua berlisensi terbuka, dan notebook mengunduh sendiri bagian yang diperlukannya.");
TB(s, [["Data", "Dipakai untuk", "Lisensi"],
  ["DELUGE (Zenodo 23733318)", "43.978 hari banjir terpetakan satelit di 11.124 unit di seluruh dunia; cuaca harian ERA5-Land 1999–2026", "CC BY 4.0"],
  ["Groundsource (Google, 2026)", "2,6 juta kejadian banjir dari artikel berita; dipakai untuk uji kedua", "CC BY 4.0"],
  ["HydroATLAS / HydroBASINS", "Batas unit hidrologi dan atributnya (luas, iklim, kemiringan)", "CC BY 4.0"],
  ["Open-Meteo (ERA5, ECMWF IFS)", "Cuaca langsung untuk situs dan hujan pada sel 28 km", "CC BY 4.0"],
  ["Natural Earth; WorldPop 2020", "Batas negara; jumlah penduduk untuk Atlas", "Domain publik; CC BY 4.0"]],
  { x: M, y: 2.0, colW: [3.3, 6.0, 2.83], headH: 0.5, rowH: 0.7, size: 14 });
T(s, "Tidak ada data yang diminta secara khusus. Notebook mengunduh sendiri 533 MB yang diperlukannya.", { x: M, y: 6.25, w: CW, h: 0.5, size: 16 });

s = S("ISI", "Hasil uji", "Uji pertama: hari banjir terpetakan satelit berperingkat tinggi, tetapi datanya tipis",
  "Indonesia tidak pernah dipakai untuk melatih model. Hari banjir yang terpetakan satelit rata-rata berada di atas 78,7% hari lain di unitnya. Namun hanya ada 38 tanggal banjir, sehingga selang semua skor tumpang-tindih dan model belum jelas lebih baik daripada skor yang hanya tahu tanggal. Karena itu kami menambahkan uji kedua.");
T(s, "0,787", { x: M, y: 1.9, w: 4.6, h: 1.25, size: 72, bold: true, color: "accent1", font: "head" });
T(s, "ROC AUC dalam unit (0,5 = tebakan acak); selang kepercayaan 95%: 0,739–0,831", { x: M, y: 3.2, w: 4.6, h: 0.75, size: 15 });
T(s, "416 hari banjir  ·  38 tanggal  ·  123 unit\nIndonesia tidak pernah dipakai untuk melatih model", { x: M, y: 4.1, w: 4.6, h: 0.8, size: 14, color: "accent6" });
R(s, { x: M, y: 5.15, w: 4.6, h: 1.65, fill: "lt2", radius: 0.14 });
T(s, "Dengan 38 tanggal, selang semua skor tumpang-tindih. Model belum jelas lebih baik daripada kalender saja (+0,030; selang −0,020 sampai +0,081).", { x: M + 0.25, y: 5.3, w: 4.1, h: 1.35, size: 14 });
I(s, "uji-satelit.png", "Enam skor pada uji satelit dengan selang kepercayaan 95%: model 0,787; jumlah tiga sinyal 0,784; hujan 30 hari 0,767; kelembapan tanah 0,764; hujan 7 hari 0,759; kalender 0,757", { x: 5.6, y: 1.95, w: 7.13, h: 4.85 });

s = S("ISI", "Hasil uji", "Uji kedua: pada 58.411 hari banjir yang diberitakan, model jelas mengungguli kalender",
  "Catatan kedua dikumpulkan dengan cara lain: banjir yang diberitakan media, dan model belum pernah melihatnya. Hasilnya 0,781 dan 0,765, hampir sama dengan uji satelit. Di sini skor yang hanya tahu tanggal cuma mendapat 0,656 dan 0,663, jadi cuaca hari itu memang menambah informasi di luar musim.");
[["0,781", "2002–2016\n8.320 hari banjir"], ["0,765", "2017–2026\n50.091 hari banjir"]].forEach(([v, l], k) => { const x = M + k * 2.4;
  R(s, { x, y: 2.0, w: 2.2, h: 2.15, fill: "lt2", radius: 0.14 });
  T(s, v, { x: x + 0.2, y: 2.15, w: 1.8, h: 0.9, size: 44, bold: true, color: "accent1", font: "head" });
  T(s, l, { x: x + 0.2, y: 3.15, w: 1.8, h: 0.8, size: 14 }); });
T(s, "Catatan berita (Groundsource) dikumpulkan dengan cara lain dan tidak pernah dilihat model.", { x: M, y: 4.35, w: 4.6, h: 0.8, size: 15 });
R(s, { x: M, y: 5.3, w: 4.6, h: 1.5, fill: "lt2", radius: 0.14 });
T(s, "Kalender saja hanya 0,656 dan 0,663. Model unggul 0,125 dan 0,101, dengan selang yang jauh dari nol.", { x: M + 0.25, y: 5.45, w: 4.1, h: 1.2, size: 14 });
I(s, "model-vs-kalender.png", "Model berbanding kalender saja: satelit 0,787 dan 0,757; berita 2002–2016 0,781 dan 0,656; berita 2017–2026 0,765 dan 0,663", { x: 5.6, y: 1.95, w: 7.13, h: 4.85 });

s = S("ISI", "Hasil uji", "Sebagian kemampuan itu adalah musim; setelah musim disingkirkan, skornya 0,67–0,73",
  "Banjir terjadi pada musim hujan, jadi sebagian skor datang hanya dari mengetahui musimnya. Untuk memisahkannya, tiap hari banjir kami bandingkan hanya dengan hari lain pada bulan kalender yang sama. Skornya turun menjadi 0,67 sampai 0,73: itulah kemampuan membedakan hari basah dari hari biasa dalam musim yang sama.");
I(s, "musim.png", "Model pada semua hari berbanding model dalam bulan kalender yang sama: satelit 0,787 dan 0,669; berita 2002–2016 0,781 dan 0,731; berita 2017–2026 0,765 dan 0,708", { x: M, y: 1.95, w: 7.13, h: 4.85 });
T(s, "Bila hari banjir hanya dibandingkan dengan hari lain pada bulan kalender yang sama:", { x: 8.2, y: 2.0, w: 4.5, h: 0.8, size: 15 });
[["0,669", "uji satelit"], ["0,731", "berita 2002–2016"], ["0,708", "berita 2017–2026"]].forEach(([v, l], k) => { const y = 2.95 + k * 0.95;
  T(s, v, { x: 8.2, y, w: 1.9, h: 0.8, size: 38, bold: true, color: "accent1", font: "head", valign: "middle" });
  T(s, l, { x: 10.2, y, w: 2.5, h: 0.8, size: 15, valign: "middle" }); });
T(s, "Itulah kemampuan yang tersisa setelah musim disingkirkan.", { x: 8.2, y: 5.95, w: 4.5, h: 0.8, size: 15, color: "accent6" });

s = S("ISI", "Hasil uji", "Di Indonesia, menjumlahkan tiga sinyal sama baiknya dengan model terlatih",
  "Ini temuan yang paling mungkin ditanyakan, jadi kami sampaikan sendiri. Tiga sinyal relatif yang dijumlahkan begitu saja, tanpa pelatihan, memberi skor yang sama dengan model terlatih di ketiga uji Indonesia. Di tingkat dunia model terlatih memang lebih baik, 0,815 berbanding 0,747, tetapi keunggulan itu tidak terlihat di Indonesia.");
I(s, "model-vs-jumlah.png", "Jumlah tiga sinyal berbanding model terlatih: dunia 0,747 dan 0,815; Indonesia satelit 0,784 dan 0,787; berita 2002–2016 0,780 dan 0,781; berita 2017–2026 0,765 dan 0,765", { x: M, y: 1.95, w: 7.5, h: 4.85 });
R(s, { x: 8.45, y: 2.0, w: 4.28, h: 1.45, fill: "dk2", radius: 0.14 });
T(s, "rain_7d_rel\n+ rain_30d_rel\n+ soil_rel", { x: 8.75, y: 2.0, w: 3.7, h: 1.45, size: 16, color: "lt1", font: "mono", valign: "middle" });
T(s, "Tiga angka ini, tanpa pelatihan, mendapat 0,784; 0,780; dan 0,765 di Indonesia: sama dengan model terlatih.", { x: 8.45, y: 3.7, w: 4.28, h: 1.2, size: 16 });
T(s, "Di tingkat dunia model terlatih lebih baik (0,815 berbanding 0,747). Kami melaporkan keduanya apa adanya: untuk Indonesia, tingkat kerawanan bisa dihitung dari tiga angka yang mudah dijelaskan.", { x: 8.45, y: 5.0, w: 4.28, h: 1.8, size: 15 });

s = S("ISI", "Hasil uji", "Dari 21 banjir yang dikenal luas, 11 mendapat tingkat Tinggi atau Sangat tinggi",
  "Kami memeriksa model terhadap banjir yang diingat semua orang, dengan tanggal dari laporan resmi dan laporan kemanusiaan. Model paling baik ketika hujan turun merata dan berlangsung berhari-hari, seperti Kalimantan Selatan 2021 dan Siklon Senyar 2025. Model paling lemah ketika unitnya luas dan hujannya lokal: Jakarta 2007 dinilai Biasa.");
[["Sangat tinggi", "7"], ["Tinggi", "4"], ["Agak tinggi", "8"], ["Biasa", "2"]].forEach(([name, n], k) => { const x = M + k * 3.09, w = k === 3 ? 2.86 : 2.85;
  R(s, { x, y: 2.0, w, h: 0.9, fill: LEVEL[name][0], radius: 0.14 });
  T(s, [{ text: n + "  ", size: 30, bold: true }, { text: name, size: 16, bold: true }], { x, y: 2.0, w, h: 0.9, size: 16, color: LEVEL[name][1], align: "center", valign: "middle" }); });
[["Kalimantan Selatan, Januari 2021", "99,5%", "Sangat tinggi: hujan merata selama berhari-hari", "accent3"],
 ["Siklon Senyar, November 2025", "99,9–100%", "Sangat tinggi di Tapanuli dan Aceh Tamiang", "accent3"],
 ["Jakarta, Februari 2007", "64%", "Biasa, padahal hujan di lokasinya berada di atas 98–99% hari", "accent6"]].forEach(([head, v, sub, color], k) => { const x = M + k * (w3 + 0.3);
  R(s, { x, y: 3.15, w: w3, h: 2.65, fill: "lt2", radius: 0.14 });
  T(s, head, { x: x + 0.3, y: 3.35, w: w3 - 0.6, h: 0.4, size: 16, bold: true });
  T(s, v, { x: x + 0.3, y: 3.85, w: w3 - 0.6, h: 0.85, size: 36, bold: true, color, font: "head" });
  T(s, sub, { x: x + 0.3, y: 4.85, w: w3 - 0.6, h: 0.8, size: 14 }); });
T(s, "Angka adalah bagian hari unit itu yang dinilai lebih rendah, diambil yang tertinggi dalam tiga hari sebelum dan sesudah tanggal kejadian. Hanya 1 dari 21 banjir ini ada dalam catatan satelit; semuanya ada dalam catatan berita.", { x: M, y: 6.0, w: CW, h: 0.85, size: 14, color: "accent6" });

s = S("ISI", "Hasil uji", "Jakarta 2007 terlewat karena unitnya luas, tetapi grid 28 km tidak lebih baik secara umum",
  "Unit yang memuat Jakarta luasnya 26.201 km², sehingga hujan lebat di kota hilang dalam rata-rata unit. Maka kami menguji apakah memberi skor pada sel 28 km di lokasinya lebih baik. Aturannya ditetapkan sebelum uji dijalankan, dan hasilnya tidak lolos: hujan lokal saja sedikit lebih rendah daripada skor unit. Karena itu tingkat tetap memakai unit, dan situs menampilkan hujan lokal di sampingnya.");
T(s, "26.201 km²", { x: M, y: 1.95, w: 4.4, h: 0.8, size: 40, bold: true, color: "accent2", font: "head" });
T(s, "luas unit yang memuat Jakarta, dari ujung barat Pulau Jawa sampai Cirebon", { x: M, y: 2.8, w: 4.4, h: 0.8, size: 15 });
T(s, "98–99%", { x: M, y: 3.95, w: 4.4, h: 0.8, size: 40, bold: true, color: "accent1", font: "head" });
T(s, "hari di sel 28 km Jakarta yang hujan 7 harinya lebih rendah daripada awal Februari 2007", { x: M, y: 4.8, w: 4.4, h: 0.8, size: 15 });
T(s, "Uji grid 28 km: 132.920 hari banjir yang diberitakan di 1.257 sel (ROC AUC dalam sel)", { x: 5.5, y: 1.95, w: 7.23, h: 0.35, size: 13.5, color: "accent6" });
TB(s, [["Skor yang diberikan pada hari-hari sel", "2002–2016", "2017–2026"], ["Skor model untuk unitnya", "0,795", "0,757"], ["Hujan 7 dan 30 hari pada sel itu sendiri", "0,789", "0,753"],
  ["Hujan sel dijumlahkan dengan tiga sinyal unit", "0,798", "0,761"], ["Model yang dilatih dengan banjir Indonesia", "0,806", "0,763"]],
  { x: 5.5, y: 2.4, colW: [4.43, 1.4, 1.4], headH: 0.5, rowH: 0.55, size: 14, center: [1, 2] });
R(s, { x: 5.5, y: 5.35, w: 7.23, h: 1.5, fill: "lt2", radius: 0.14 });
T(s, "Aturan ditetapkan sebelum uji dijalankan: skor lokal menggantikan skor unit hanya jika unggul lebih dari 0,02 pada kedua periode. Itu tidak terpenuhi, jadi tingkat kerawanan tetap memakai skor unit dan situs menampilkan hujan lokal di sampingnya.", { x: 5.75, y: 5.47, w: 6.73, h: 1.26, size: 14 });

s = S("ISI", "Demo dan batasan", "Demo: tingkat kerawanan unit dan hujan di lokasi tampil berdampingan",
  "Di situs, pengunjung mencari tempat atau mengeklik peta, lalu memilih tanggal. Untuk Jakarta pada 2 Februari 2007 unitnya dinilai Biasa, tetapi baris hujan lokal menunjukkan 121 mm, di atas 98% hari, dengan peringatan bahwa banjir lokal tetap mungkin. Untuk Kalimantan Selatan pada 14 Januari 2021 hasilnya Sangat tinggi. Angka 41% adalah nilai pada hari itu sendiri; tabel di notebook mengambil nilai tertinggi dalam tiga hari sebelum dan sesudahnya, yaitu 64%, dan keduanya bertingkat Biasa. Tangkapan layar ini dari versi berbahasa Indonesia yang dijalankan secara lokal.");
R(s, { x: M, y: 1.95, w: 5.95, h: 3.95, fill: "lt2", radius: 0.14 });
I(s, "situs-jakarta-2007.png", "Situs untuk Jakarta, 2 Februari 2007: Biasa, 41% dari semua hari; hujan 7 hari di sel 28 km 121 mm, di atas 98% hari", { x: M + 0.1, y: 2.05, w: 5.75, h: 3.75 });
R(s, { x: 6.78, y: 1.95, w: 5.95, h: 3.95, fill: "lt2", radius: 0.14 });
I(s, "situs-kalsel-2021.png", "Situs untuk Kalimantan Selatan, 14 Januari 2021: Sangat tinggi, 99,7% dari semua hari; hujan lokal 160 mm, di atas 99,5% hari", { x: 6.88, y: 2.05, w: 5.75, h: 3.75 });
T(s, "Jakarta, 2 Februari 2007: unit dinilai Biasa (41% pada hari itu), tetapi hujan 7 hari di lokasi 121 mm, di atas 98% hari.", { x: M, y: 6.0, w: 5.95, h: 0.8, size: 14.5 });
T(s, "Kalimantan Selatan, 14 Januari 2021: Sangat tinggi (99,7%); hujan lokal 160 mm, di atas 99,5% hari.", { x: 6.78, y: 6.0, w: 5.95, h: 0.8, size: 14.5 });

s = S("ISI", "Demo dan batasan", "Ini bukan peringatan dini, dan tingkat Biasa tidak berarti aman",
  "Kami ingin juri tahu persis batasnya. Keluarannya peringkat, bukan peluang dan bukan peringatan. Hampir separuh hari banjir terpetakan jatuh pada hari bertingkat Biasa. Prakiraan beberapa hari ke depan belum pernah diuji, dan langkah berikutnya adalah mencoba data hujan satelit, karena di situlah batas skornya.");
T(s, "46%", { x: M, y: 1.95, w: 4.0, h: 1.5, size: 88, bold: true, color: "accent2", font: "head" });
T(s, "hari banjir terpetakan jatuh pada hari bertingkat Biasa", { x: M, y: 3.55, w: 3.9, h: 0.9, size: 17 });
[["Bukan peringatan dini", "Keluarannya peringkat, bukan peluang. Dalam keadaan darurat, ikuti BMKG dan BNPB."],
 ["Biasa tidak berarti aman", "Situs dan notebook mengatakannya secara terang, tepat di samping hasil."],
 ["Prakiraan belum diuji", "Sampai 9 hari ke depan memakai ECMWF IFS. Masukannya memberi tingkat yang sama pada 78% hari; kemampuan per jarak hari belum diukur."],
 ["Langkah berikut: data hujan", "ERA5 kurang menangkap hujan lebat tropis. CHIRPS, IMERG, dan GSMaP belum dicoba."]].forEach(([head, body], k) =>
  card(s, 5.0 + (k % 2) * 3.94, 1.95 + Math.floor(k / 2) * 2.5, 3.79, 2.35, head, body));

s = S("PENUTUP", "Demo dan batasan", "Semua bisa diulang: satu notebook, sekitar 4 menit di Colab, tanpa GPU",
  "Siapa pun bisa mengulang semua angka tadi. Notebook mengunduh sendiri datanya dan selesai dalam sekitar 4 menit tanpa GPU. Versi Indonesia dan Inggris menjalankan kode yang sama, dan itu diperiksa saat notebook dibangun. Kode, data turunan, hasil uji, dan kelemahannya ada di repositori.");
[["4 menit", "dari folder kosong sampai selesai, tanpa GPU"], ["533 MB", "data terbuka yang diunduh sendiri oleh notebook"],
 ["49 / 48", "sel pada versi Inggris dan Indonesia; kodenya sama dan diperiksa saat dibangun"], ["0,0", "selisih prediksi antara model hasil jalan ulang dan model di repositori"]].forEach(([v, l], k) => { const x = M + k * 3.09, w = k === 3 ? 2.86 : 2.85;
  R(s, { x, y: 2.0, w, h: 2.4, fill: "1D3D54", radius: 0.14 });
  T(s, v, { x: x + 0.25, y: 2.2, w: w - 0.5, h: 0.75, size: 34, bold: true, color: "lt1", font: "head" });
  T(s, l, { x: x + 0.25, y: 3.05, w: w - 0.5, h: 1.2, size: 14.5, color: "lt1" }); });
T(s, [{ text: "Notebook  ", bold: true, color: "9EC5F4" }, { text: "caravan/notebooks/indonesia_flood_whatif_id.ipynb", br: true },
      { text: "Demo  ", bold: true, color: "9EC5F4" }, { text: "https://indonesia-flood-whatif.pages.dev", br: true },
      { text: "Repositori  ", bold: true, color: "9EC5F4" }, { text: "https://github.com/runsdev/rotten-capybara" }], { x: M, y: 4.8, w: CW, h: 1.3, size: 18, color: "lt1" });
T(s, "Kode, data turunan, hasil uji, dan kelemahannya ada di repositori.", { x: M, y: 6.3, w: CW, h: 0.45, size: 16, color: "9EC5F4" });

s = S("ISI", "Cadangan", "Cadangan: unit hidrologi bukan DAS resmi, dan ukurannya sangat beragam",
  "Bila ditanya soal satuan wilayah: unitnya adalah satuan HydroBASINS level 6 yang digabung dengan seluruh hulunya, bukan DAS resmi. Sebagian adalah daerah tangkapan satu sungai, sebagian lagi gabungan daerah tangkapan pesisir kecil. Karena itu kami menyebutnya unit hidrologi dan mengujinya juga pada grid 28 km.");
stat(s, M, 2.0, w3, 2.4, "44–85.670 km²", "luas 123 unit uji; mediannya 6.254 km²", "accent1", 28);
stat(s, M + w3 + 0.3, 2.0, w3, 2.4, "44 dari 123", "unit terdiri atas beberapa bagian terpisah", "accent1", 28);
stat(s, M + 2 * (w3 + 0.3), 2.0, w3, 2.4, "23", "unit membentang lebih dari 300 km", "accent1", 28);
T(s, "Tiap unit adalah satuan HydroBASINS level 6 yang digabung dengan seluruh hulunya, sehingga unit pada sungai yang sama saling bersarang. Sebagian adalah daerah tangkapan satu sungai, sebagian lagi gabungan daerah tangkapan pesisir kecil. Karena itu kami menyebutnya unit hidrologi, bukan DAS.", { x: M, y: 4.85, w: CW, h: 1.6, size: 16 });

s = S("ISI", "Cadangan", "Cadangan: apa arti \"hari banjir\" pada kedua catatan",
  "Bila ditanya soal label: pada catatan satelit, tanggalnya adalah hari mulainya kejadian menurut Dartmouth Flood Observatory, dan satu kejadian sering mencakup beberapa provinsi. Catatan berita disusun dengan model bahasa dan lebih banyak tentang kota. Keduanya punya kelemahan yang berbeda, dan justru karena itu kami memakai keduanya.");
[["Catatan satelit (DELUGE)", ["Tanggalnya adalah hari mulainya kejadian menurut Dartmouth Flood Observatory", "416 hari banjir berasal dari 38 tanggal", "43 unit bertanggal sama: 18 Januari 2016", "Hanya 1 dari 21 banjir yang dikenal luas tercatat"]],
 ["Catatan berita (Groundsource)", ["Disusun Google dari artikel berita dengan bantuan model bahasa", "60% kejadian benar lokasi dan tanggalnya; 82% cukup benar untuk dipakai", "Di unit yang memuat Jakarta, 72% hari sejak 2017 tercatat banjir", "Dalam tahun yang sama skor tetap 0,76 sampai 0,77"]]].forEach(([head, items], k) => { const x = M + k * 6.22;
  R(s, { x, y: 2.0, w: 5.92, h: 3.9, fill: "lt2", radius: 0.14 });
  T(s, head, { x: x + 0.35, y: 2.25, w: 5.2, h: 0.45, size: 18, bold: true });
  T(s, items, { x: x + 0.35, y: 2.95, w: 5.2, h: 2.7, size: 15, bullets: true }); });
T(s, "Kedua catatan punya kelemahan yang berbeda, dan hanya 13% hari banjir satelit disertai laporan berita dalam rentang tiga hari. Karena itu keduanya dipakai.", { x: M, y: 6.1, w: CW, h: 0.8, size: 15, color: "accent6" });

s = S("ISI", "Cadangan", "Cadangan: lima upaya menaikkan skor hanya menggeser sekitar 0,01 atau kurang",
  "Bila ditanya mengapa skornya tidak lebih tinggi: kami sudah mencoba lima hal, masing-masing dengan aturan penerimaan yang ditetapkan lebih dulu, dan tidak ada yang lolos. Yang menahan skor bukan cara belajarnya dan bukan ukuran unitnya. Yang belum dicoba adalah data hujan yang lebih baik.");
TB(s, [["Percobaan", "Hasil di Indonesia", "Skrip"],
  ["Debit sungai hasil model (GEOGLOWS)", "tidak membantu", "geoglows_experiment.py"],
  ["Hujan 1 hari, 3 hari, dan hari terbasah; 1.000 putaran", "+0,001", "short_rain_experiment.py"],
  ["Dilatih hanya dengan 973 unit", "sama", "geoglows_experiment.py"],
  ["Hujan pada sel 28 km di lokasi", "−0,005", "cell_experiment.py"],
  ["Model dilatih dengan 118.244 hari banjir yang diberitakan di Indonesia", "+0,012 dan +0,005", "cell_experiment.py --train"]],
  { x: M, y: 2.0, colW: [6.1, 2.6, 3.43], headH: 0.5, rowH: 0.68, size: 14 });
T(s, "Aturan penerimaan ditetapkan sebelum tiap uji dijalankan, dan tidak ada yang lolos. Yang belum dicoba adalah data hujan yang lebih baik: CHIRPS, IMERG, dan GSMaP.", { x: M, y: 6.05, w: CW, h: 0.8, size: 15 });

s = S("ISI", "Cadangan", "Cadangan: bedanya dengan layanan banjir yang sudah ada",
  "Bila ditanya apa bedanya dengan layanan yang ada: kami tidak menggantikan peringatan BMKG, peta bahaya InaRISK, atau laporan warga di PetaBencana. Yang kami tawarkan adalah cara yang sepenuhnya terbuka dan bisa diulang, dengan hasil uji yang dilaporkan lengkap. Dalam keadaan darurat, rujukannya tetap BMKG dan BNPB.");
TB(s, [["Layanan", "Yang diberikannya"], ["BMKG", "Peringatan hujan dan cuaca"], ["InaRISK (BNPB)", "Peta indeks bahaya yang tetap, tanpa tanggal"], ["PetaBencana.id", "Laporan banjir dari warga secara langsung"],
  ["Indonesia Flood What-If", "Hanya data terbuka, bisa dijalankan ulang oleh siapa pun dalam sekitar 4 menit, dan melaporkan hasil ujinya termasuk kelemahannya. Bukan layanan peringatan."]],
  { x: M, y: 2.0, colW: [3.4, 8.73], headH: 0.5, rowH: 0.8, size: 15, lastBold: true });
T(s, "Dalam keadaan darurat, ikuti BMKG dan BNPB.", { x: M, y: 6.25, w: CW, h: 0.45, size: 16, color: "accent6" });

// ---------- shared geometry ----------
const hex = c => THEME.colors[c] || c;
function fit(e) {      // an image keeps its shape inside its box, centred; the size comes from the PNG header
  const b = fs.readFileSync(path.join(__dirname, "assets", e.file));
  const iw = b.readUInt32BE(16), ih = b.readUInt32BE(20), k = Math.min(e.w / iw, e.h / ih);
  return { x: e.x + (e.w - iw * k) / 2, y: e.y + (e.h - ih * k) / 2, w: iw * k, h: ih * k };
}
const runs = e => (Array.isArray(e.text) ? e.text : [e.text]).map(r => (typeof r === "string" ? { text: r } : r));

// ---------- PowerPoint ----------
async function pptx() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.title = "Indonesia Flood What-If";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const SCHEME = { dk1: C.text1, lt1: C.background1, dk2: C.text2, lt2: C.background2, accent1: C.accent1, accent2: C.accent2,
                   accent3: C.accent3, accent4: C.accent4, accent5: C.accent5, accent6: C.accent6 };
  const col = c => SCHEME[c] || c;
  const title = (color, o) => ({ placeholder: { options: { name: "title", type: "title", x: M, y: 0.4, w: CW, h: 1.3, fontSize: 32, bold: true,
    color, align: "left", valign: "top", margin: 0, ...o }, text: "" } });
  const number = color => ({ x: W - M - 0.6, y: H - 0.5, w: 0.6, h: 0.3, fontSize: 11, color, align: "right" });
  pres.defineSlideMaster({ title: "JUDUL", background: { color: THEME.colors.dk2 }, objects: [title(C.background1, { y: 1.15, w: 6.6, h: 1.75, fontSize: 50 })] });
  pres.defineSlideMaster({ title: "ISI", background: { color: THEME.colors.lt1 }, objects: [title(C.text1)], slideNumber: number(THEME.colors.accent6) });
  pres.defineSlideMaster({ title: "PENUTUP", background: { color: THEME.colors.dk2 }, objects: [title(C.background1)], slideNumber: number("9EC5F4") });

  let section;
  slides.forEach((d, n) => {
    if (d.section !== section) pres.addSection({ title: (section = d.section) });
    const sl = pres.addSlide({ masterName: d.layout, sectionTitle: d.section });
    sl.addText(d.title, { placeholder: "title" });
    sl.addNotes(d.notes);
    d.els.forEach((e, k) => {
      const objectName = `${e.t === "img" ? "Gambar" : e.t === "table" ? "Tabel" : e.t === "rect" ? "Latar" : "Teks"} ${n + 1}.${k + 1}`;
      if (e.t === "rect") sl.addShape(pres.ShapeType.roundRect, { x: e.x, y: e.y, w: e.w, h: e.h, fill: { color: col(e.fill) }, rectRadius: e.radius, objectName });
      else if (e.t === "img") sl.addImage({ path: path.join(__dirname, "assets", e.file), ...fit(e), altText: e.alt, objectName });
      else if (e.t === "table") {
        const rows = e.rows.map((r, i) => r.map((c, j) => ({ text: c, options: {
          bold: i === 0 || (e.lastBold && i === e.rows.length - 1 && j === 0), color: col(i === 0 ? "lt1" : "dk1"), fill: { color: col(i === 0 ? "dk2" : i % 2 ? "lt1" : "lt2") },
          align: (e.center || []).includes(j) ? "center" : "left", valign: "middle" } })));
        sl.addTable(rows, { x: e.x, y: e.y, w: e.colW.reduce((a, b) => a + b), colW: e.colW, rowH: [e.headH, ...Array(e.rows.length - 1).fill(e.rowH)],
          fontSize: e.size, border: { type: "solid", pt: 0.75, color: "DDE1DC" }, objectName });
      } else {
        const rs = runs(e), last = rs.length - 1;
        sl.addText(rs.map((r, i) => ({ text: r.text, options: { bold: r.bold, fontSize: r.size, color: r.color && col(r.color),
          bullet: e.bullets ? true : undefined, breakLine: e.bullets ? i < last : !!r.br } })), {
          x: e.x, y: e.y, w: e.w, h: e.h, fontSize: e.size, bold: e.bold, color: col(e.color || "dk1"), align: e.align || "left", valign: e.valign || "top",
          margin: 0, isTextBox: true, charSpacing: e.spacing, paraSpaceAfter: e.bullets ? 8 : undefined,
          fontFace: e.font === "head" ? "+mj-lt" : e.font === "mono" ? "Courier New" : undefined, objectName });
      }
    });
  });
  await pres.writeFile({ fileName: OUT + ".pptx" });

  // pptxgenjs cannot write theme colours: put ours into the theme part, so the scheme colours above resolve to them
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT + ".pptx"));
  const part = "ppt/theme/theme1.xml", xml = await zip.file(part).async("string");
  const scheme = `<a:clrScheme name="${THEME.name}">` + Object.entries(THEME.colors).map(([k, v]) => `<a:${k}><a:srgbClr val="${v}"/></a:${k}>`).join("") + "</a:clrScheme>";
  const themed = xml.replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, scheme);
  if (!themed.includes(scheme)) throw new Error("the theme part has no colour scheme to replace");
  zip.file(part, themed);
  for (const name of Object.keys(zip.files)) if (zip.files[name].dir) delete zip.files[name];   // folder entries stop some cloud viewers opening the file
  fs.writeFileSync(OUT + ".pptx", await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

// ---------- the same slides as HTML, for the PDF and the fit check ----------
function html() {
  const esc = t => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/\n/g, "<br>");
  const box = e => `left:${e.x}in;top:${e.y}in;width:${e.w}in;height:${e.h}in;`;
  const font = e => (e.font === "head" ? "Cambria" : e.font === "mono" ? "'Courier New'" : "Calibri");
  const el = e => {
    if (e.t === "rect") return `<div style="position:absolute;${box(e)}background:#${hex(e.fill)};border-radius:${e.radius}in"></div>`;
    if (e.t === "img") return `<img src="../assets/${e.file}" alt="${esc(e.alt)}" style="position:absolute;${box(fit(e))}">`;
    if (e.t === "table") return `<table style="position:absolute;left:${e.x}in;top:${e.y}in;width:${e.colW.reduce((a, b) => a + b)}in;font-size:${e.size}pt">`
      + `<colgroup>${e.colW.map(w => `<col style="width:${w}in">`).join("")}</colgroup>`
      + e.rows.map((r, i) => `<tr style="height:${i ? e.rowH : e.headH}in;background:#${hex(i === 0 ? "dk2" : i % 2 ? "lt1" : "lt2")};color:#${hex(i === 0 ? "lt1" : "dk1")}">`
        + r.map((c, j) => `<td class="t" style="text-align:${(e.center || []).includes(j) ? "center" : "left"};font-weight:${i === 0 || (e.lastBold && i === e.rows.length - 1 && j === 0) ? 700 : 400}"><div>${esc(c)}</div></td>`).join("") + "</tr>").join("") + "</table>";
    const inner = e.bullets ? `<ul>${runs(e).map(r => `<li>${esc(r.text)}</li>`).join("")}</ul>`
      : runs(e).map(r => `<span style="${r.bold ? "font-weight:700;" : ""}${r.size ? `font-size:${r.size}pt;` : ""}${r.color ? `color:#${hex(r.color)};` : ""}">${esc(r.text)}</span>${r.br ? "<br>" : ""}`).join("");
    return `<div class="t" style="position:absolute;${box(e)}display:flex;flex-direction:column;justify-content:${{ middle: "center", bottom: "flex-end" }[e.valign] || "flex-start"};`
      + `font:${e.bold ? 700 : 400} ${e.size}pt ${font(e)};color:#${hex(e.color || "dk1")};text-align:${e.align || "left"};${e.spacing ? `letter-spacing:${e.spacing}pt;` : ""}"><div>${inner}</div></div>`;
  };
  const page = (d, n) => { const dark = d.layout !== "ISI", big = d.layout === "JUDUL";
    const t = big ? { x: M, y: 1.15, w: 6.6, h: 1.75, size: 50 } : { x: M, y: 0.4, w: CW, h: 1.3, size: 32 };
    return `<section class="s" style="background:#${hex(dark ? "dk2" : "lt1")}"><div class="t" style="position:absolute;${box(t)}font:700 ${t.size}pt Cambria;color:#${hex(dark ? "lt1" : "dk1")}"><div>${esc(d.title)}</div></div>`
      + d.els.map(el).join("") + (big ? "" : `<div style="position:absolute;right:${M}in;top:${H - 0.5}in;font:11pt Calibri;color:#${dark ? "9EC5F4" : hex("accent6")}">${n + 1}</div>`) + "</section>"; };
  // a text box "fits" when its text, laid out 3% narrower than the box (PowerPoint breaks lines a little earlier or later than Chrome), is no taller than the box
  return `<!doctype html><html lang="id"><head><meta charset="utf-8"><title>Indonesia Flood What-If</title><style>
@page{size:${W}in ${H}in;margin:0}html,body{margin:0}*{box-sizing:border-box}
.s{position:relative;width:${W}in;height:${H}in;overflow:hidden;page-break-after:always;font-family:Calibri}
.s:last-of-type{page-break-after:auto}#fit{display:none}
.t{line-height:1.2}.t>div{width:97%}.t[style*="center"]>div{margin:0 auto}
table{border-collapse:collapse;table-layout:fixed;font-family:Calibri}td{padding:.05in .1in;border:.75pt solid #DDE1DC;vertical-align:middle}td>div{width:97%}
ul{margin:0;padding-left:.3in}li{margin-bottom:8pt}</style></head><body>${slides.map(page).join("")}
<pre id="fit"></pre><script>document.getElementById("fit").textContent=[...document.querySelectorAll(".s")].flatMap((s,n)=>[...s.querySelectorAll(".t")]
.filter(b=>b.firstElementChild.scrollHeight>b.clientHeight+1||b.firstElementChild.scrollWidth>b.clientWidth+1).map(b=>"slide "+(n+1)+": "+b.textContent.slice(0,60))).join("\\n")||"all text fits"</script></body></html>`;
}

(async () => {
  await pptx();
  fs.mkdirSync(path.join(__dirname, "build"), { recursive: true });
  const page = path.join(__dirname, "build", "preview.html");
  fs.writeFileSync(page, html());
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "deck-build-"));
  const chrome = (...a) => spawnSync(CHROME, ["--headless=new", "--disable-gpu", "--no-first-run", `--user-data-dir=${profile}`, ...a, "file:///" + page.replace(/\\/g, "/")], { encoding: "utf8" });
  const dom = chrome("--virtual-time-budget=5000", "--dump-dom").stdout || "";
  const report = (dom.match(/<pre id="fit">([\s\S]*?)<\/pre>/) || [, "Chrome not found: the fit check and the PDF were skipped"])[1];
  chrome("--no-pdf-header-footer", `--print-to-pdf=${OUT}.pdf`);
  console.log(`${slides.length} slides -> ${path.basename(OUT)}.pptx${fs.existsSync(OUT + ".pdf") ? " and .pdf" : ""}\nfit check: ${report}`);
  if (report !== "all text fits") process.exitCode = 1;
})();
