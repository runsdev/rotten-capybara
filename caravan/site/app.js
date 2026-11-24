import { plan, requestUrl, inputsFrom, makeModel, features, percentile, levelOf, wetnessPct, findBasins, addDays,
         cellKey, cellPoints, localUrl, rain7From, rainShare } from "./whatif.js";

const $ = id => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
const nf = new Intl.NumberFormat("id", { maximumFractionDigits: 0 });
const f3 = v => v.toLocaleString("id", { minimumFractionDigits: 3, maximumFractionDigits: 3 });
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
// the visitor's own date: toISOString() alone is the UTC date, a day behind before 07:00 WIB
const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
const pctTxt = v => { const d = v >= 0.995 && v < 1 ? 1 : 0; return v.toLocaleString("id", { style: "percent", minimumFractionDigits: d, maximumFractionDigits: d }); };
// level and island names are keys in the data; only what is shown is translated
const LV_COLOR = { "Very high": "--vhigh", "High": "--high", "Elevated": "--elevated", "Typical": "--typical" };
const LV_NAME = { "Very high": "Sangat tinggi", "High": "Tinggi", "Elevated": "Agak tinggi", "Typical": "Biasa" };
const ISLAND = { "Sumatra": "Sumatera", "Java": "Jawa", "Bali & Nusa Tenggara": "Bali dan Nusa Tenggara" };

const load = f => fetch(f).then(r => { if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.json(); });
const [site, modelJson, geo, cells] = await Promise.all(["data/basins.json", "data/model.json", "data/basins.geojson", "data/cells.json"].map(load))
  .then(d => { if (!window.L) throw new Error("Leaflet did not load"); return d; })
  .catch(e => { $("panel").replaceChildren(el("p", "Peta dan data unit tidak dapat dimuat. Periksa koneksi internet, lalu muat ulang halaman ini.", "error")); throw e; });
const model = makeModel(modelJson), B = new Map(site.basins.map(b => [b.id, b]));
const island = b => ISLAND[b.island] || b.island;
const name = b => b.city ? `sekitar ${b.city} · ${island(b)}` : `${b.province} · ${island(b)}`;
const areaOf = b => 10 ** b.stat[0];                       // stat[0] is log10 of the unit's area in km2

// ---------- notes ----------
const R = Object.fromEntries(site.results.map(r => [r.method, r]));
const [P1, P2] = [...new Set(site.news.map(r => r.period))];
const N = (period, method) => site.news.find(r => r.period === period && r.method === method);
const span = p => p.replace(/[-–]/, " sampai ");          // "2002-2016" or "1999–2021" -> "2002 sampai 2016"
const areas = site.basins.map(areaOf).sort((a, c) => a - c), medianArea = Math.round(areas[areas.length >> 1] / 100) * 100;
const tested = site.basins.filter(b => b.tested).length;
[
  `Model ini adalah pengklasifikasi gradient boosting yang dilatih dengan ${nf.format(site.n_train_floods)} hari ketika satelit memetakan banjir sungai di luar Indonesia. Masukannya adalah hujan 7 hari dan 30 hari terakhir serta kelembapan tanah lapisan atas. Ketiganya dibandingkan dengan catatan unit itu sendiri. Luas dan iklim unit juga ikut menjadi masukan.`,
  `Model diuji dua kali di Indonesia, yang tidak pernah dilihatnya saat pelatihan. Pada 416 hari banjir yang terpetakan satelit, hari banjir rata-rata berperingkat di atas ${pctTxt(R.model["mean rank"])} hari lain di unitnya, dan ${pctTxt(R.model["top 5%"])} masuk 5% teratas unitnya. Pada banjir yang diberitakan media (Groundsource), ROC AUC dalam unit adalah ${f3(N(P1, "model").auc)} untuk ${nf.format(N(P1, "model").flood_days)} hari banjir tahun ${span(P1)} dan ${f3(N(P2, "model").auc)} untuk ${nf.format(N(P2, "model").flood_days)} hari banjir tahun ${span(P2)}. Nilai 0,5 setara dengan tebakan acak.`,
  `Sebagian dari kemampuan itu berasal dari musim. Skor yang hanya tahu tanggal mencapai ${f3(R["calendar only"]["mean rank"])} pada uji satelit, sedangkan model ${f3(R.model["mean rank"])}; pada uji berita skor itu hanya ${f3(N(P1, "calendar only").auc)} dan ${f3(N(P2, "calendar only").auc)}. Di Indonesia, tiga sinyal masukan yang dijumlahkan begitu saja, tanpa pelatihan, mendapat skor yang sama dengan model terlatih (${f3(R["sum of the three signals"]["mean rank"])}, ${f3(N(P1, "sum of the three signals").auc)} dan ${f3(N(P2, "sum of the three signals").auc)}).`,
  `Baris "hujan 7 hari di sekitar titik ini" melihat sel grid ERA5 28 km di titik yang dipilih, karena rata-rata sebuah unit yang luas bisa menyembunyikan hujan lokal. Dalam uji pada banjir yang diberitakan, hujan lokal saja tidak memeringkat hari banjir lebih baik daripada skor unit (${f3(site.local_test[P1].cell)} berbanding ${f3(site.local_test[P1].unit)} pada ${span(P1)}, dan ${f3(site.local_test[P2].cell)} berbanding ${f3(site.local_test[P2].unit)} pada ${span(P2)}). Karena itu tingkat kerawanan tetap berasal dari unit, dan hujan lokal ditampilkan sebagai keterangan tambahan.`,
  `Cuaca unit dirata-ratakan dari paling banyak sembilan titik di dalamnya. Untuk tanggal yang lebih dari lima hari lalu dipakai reanalisis ERA5, keluarga data yang dipelajari model; untuk tanggal terbaru dan mendatang dipakai prakiraan ECMWF IFS. Dibandingkan dengan data uji, masukan ini memberi tingkat yang sama pada ${pctTxt(site.agreement.era5)} hari dengan ERA5 dan ${pctTxt(site.agreement.ifs)} dengan IFS. Kemampuan untuk tanggal sampai sembilan hari ke depan belum pernah diuji.`,
  `Penilaiannya berlaku untuk seluruh unit (median luas ${nf.format(medianArea)} km²), tidak untuk satu jalan tertentu. Model tidak tahu apa-apa tentang drainase, bendungan, pasang laut atau ukuran sungai, dan tidak memprakirakan ke mana air akan mengalir.`,
  `Hasilnya adalah peringkat seberapa rawan banjir suatu kondisi. Peringkat ini bukan peluang terjadinya banjir, dan tidak dimaksudkan sebagai peringatan. Tingkat Biasa juga tidak berarti aman: ${pctTxt(site.typical_share)} hari banjir yang terpetakan satelit terjadi pada hari bertingkat Biasa. Dalam keadaan darurat, ikuti arahan BMKG dan BNPB.`,
  `Situs ini mencakup ${site.basins.length} dari 231 unit hidrologi di Indonesia. Sebanyak ${tested} unit yang banjirnya terpetakan satelit antara 2002 dan 2016 dipakai untuk menguji model. Sisanya, ${site.basins.length - tested} unit, tidak punya banjir terpetakan untuk pengujian, tetapi dihitung dengan cara yang sama. Catatan acuan tiap unit (1999 sampai 2021) berasal dari arsip Open-Meteo, sumber yang sama dengan cuaca langsung.`,
].forEach(t => $("notes").append(el("li", t)));

// ---------- map ----------
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const map = L.map("map", { zoomSnap: 0.5, minZoom: 4, zoomAnimation: !still, fadeAnimation: !still, markerZoomAnimation: !still, inertia: !still }).fitBounds([[-11, 95], [6, 141]]);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 12, attribution: "© kontributor OpenStreetMap" }).addTo(map);
const styleOf = f => ({ color: f.properties.ok ? css("--basin") : css("--off"), weight: 1, fillOpacity: f.properties.ok ? 0.18 : 0.12, fillColor: f.properties.ok ? css("--basin") : css("--off") });
const layers = new Map();
L.geoJSON(geo, { style: styleOf, onEachFeature: (f, layer) => layers.set(f.properties.id, layer) }).addTo(map);
let marker = null, selected = null, point = null;
map.on("click", e => choose(e.latlng.lat, e.latlng.lng));

// ---------- controls ----------
const dateInput = $("date");
dateInput.min = "1950-02-01"; dateInput.max = addDays(today(), 9); dateInput.value = today();
const hint = () => {
  const p = plan(dateInput.value, today());
  $("source-hint").textContent = !p ? "Pilih tanggal paling jauh sembilan hari ke depan." : p.source === "era5" ? "Cuaca: reanalisis ERA5" : "Cuaca: prakiraan dan analisis ECMWF IFS";
};
dateInput.addEventListener("change", () => { hint(); if (selected) run(); });
$("today").addEventListener("click", () => { dateInput.value = today(); hint(); if (selected) run(); });
hint();

let searchTimer = null;
const list = $("results");
const searchNote = t => { list.replaceChildren(el("li", t, "sub")); list.hidden = false; };
$("q").addEventListener("input", e => {
  clearTimeout(searchTimer);
  const q = e.target.value.trim();
  if (q.length < 3) { list.hidden = true; return; }
  searchTimer = setTimeout(async () => {
    searchNote("Mencari…");
    try {
      const r = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(q)}&count=8&language=id&countryCode=ID`)
        .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
      list.replaceChildren();
      (r.results || []).forEach(x => {
        const b = el("button", [x.name, x.admin2, x.admin1].filter(Boolean).join(", ")); b.type = "button";
        b.addEventListener("click", () => { list.hidden = true; $("q").value = x.name; map.setView([x.latitude, x.longitude], 8); choose(x.latitude, x.longitude); });
        const li = el("li"); li.append(b); list.append(li);
      });
      if (!list.children.length) searchNote("Tidak ada tempat di Indonesia dengan nama itu. Coba ejaan lain, atau klik langsung di peta.");
    } catch { searchNote("Pencarian tempat sedang tidak tersedia. Klik langsung di peta untuk memilih tempat."); }
  }, 300);
});
// Escape or a click anywhere else closes the list
$("search").addEventListener("keydown", e => { if (e.key === "Escape" && !list.hidden) { list.hidden = true; $("q").focus(); } });
document.addEventListener("click", e => { if (!$("search").contains(e.target)) list.hidden = true; });

// ---------- prediction ----------
function choose(lat, lon) {
  if (marker) marker.remove();
  marker = L.circleMarker([lat, lon], { radius: 6, color: css("--accent"), weight: 2, fillOpacity: 0.9 }).addTo(map);
  const hits = findBasins(geo, lon, lat);
  if (selected && layers.get(selected.id)) layers.get(selected.id).setStyle({ weight: 1 });
  selected = null;
  const P = $("panel"); P.replaceChildren();
  if (!hits.length) return P.append(el("p", "Titik itu berada di luar unit hidrologi Indonesia yang dipetakan. Coba pilih titik di daratan Indonesia.", "sub"));
  // units nest (each includes everything upstream): take the smallest one that holds the point
  const ready = hits.filter(h => h.ok && B.has(h.id)).map(h => B.get(h.id)).sort((a, c) => a.stat[0] - c.stat[0]);
  if (!ready.length) return P.append(el("p", "Unit ini belum tersedia: riwayat cuacanya belum dihitung. Unit berwarna biru sudah bisa dipakai.", "sub"));
  selected = ready[0]; point = { lat, lon };
  layers.get(selected.id)?.setStyle({ weight: 3 });
  history.replaceState(null, "", `?lat=${lat.toFixed(3)}&lon=${lon.toFixed(3)}&date=${dateInput.value}`);
  run();
}

let runId = 0;
async function run() {
  const b = selected, date = dateInput.value, p = plan(date, today()), id = ++runId;
  const P = $("panel"); P.replaceChildren(el("div", name(b), "place"));
  if (!p) return P.append(el("p", "Pilih tanggal paling jauh sembilan hari ke depan.", "error"));
  const loading = el("p", null, "sub"); loading.append(el("span", null, "spinner"), document.createTextNode(`Mengambil data cuaca 30 hari untuk ${b.points.length} titik di unit ini…`));
  P.append(loading);
  let x;
  try {
    const r = await fetch(requestUrl(b.points, p));
    if (r.status === 429) throw new Error("Batas pemakaian gratis Open-Meteo untuk koneksi Anda sudah tercapai. Coba lagi sebentar lagi.");
    if (!r.ok) throw new Error(`Layanan cuaca menjawab ${r.status}. Coba lagi sebentar lagi.`);
    x = inputsFrom(await r.json(), p);
  } catch (e) {
    if (id === runId) { loading.remove(); P.append(el("p", e.message || "Layanan cuaca tidak dapat dihubungi.", "error")); }
    return;
  }
  if (id !== runId) return;
  loading.remove();
  localRain(b, p, id, render(b, p, x));
}

function result(b, rain7, rain30, soil) {
  const pct = percentile(b, site.record_quantiles, model(features(b, rain7, rain30, soil)));
  return { pct, level: levelOf(site.levels, pct) };
}

// Rain on the 0.25-degree cell at the chosen point, next to the unit's level. It never blocks or replaces that level.
async function localRain(b, p, id, { slot, level }) {
  const key = cellKey(point.lat, point.lon);
  if (!cells.cells[key]) return;                           // sea, or a cell with no record
  try {
    const r = await fetch(localUrl(cellPoints(point.lat, point.lon), p));
    if (!r.ok) return;
    const mm = rain7From(await r.json()), share = rainShare(cells, key, mm);
    if (id !== runId) return;
    slot.textContent = `Hujan 7 hari di sekitar titik ini (sel 28 km): ${nf.format(mm)} mm, lebih tinggi daripada ${share >= 1 ? "hari mana pun" : pctTxt(share) + " hari"} di sel ini (${span(cells.record_years)}).`
      + (share >= 0.95 && (level === "Typical" || level === "Elevated")
        ? ` Hujan di titik ini jauh di atas normalnya walaupun rata-rata unit tidak. Unit ini luas (${nf.format(areaOf(b))} km²), jadi banjir lokal tetap mungkin terjadi.` : "");
  } catch { /* the unit's result stands on its own */ }
}

function render(b, p, x) {
  const P = $("panel");
  const out = el("div"); out.style.display = "grid"; out.style.gap = "0.35rem";
  const lv = el("div", null, "level"), dot = el("span", null, "dot"), lvt = el("span");
  lv.append(dot, lvt);
  const fig = el("div", null, "figure"), sentence = el("p", null, "sub"), reach = el("p", null, "note"), slot = el("p", null, "sub");
  out.append(lv, fig, sentence, reach, slot);
  const show = (rain7, rain30, soil) => {
    const { pct, level } = result(b, rain7, rain30, soil);
    lvt.textContent = LV_NAME[level]; dot.style.background = `var(${LV_COLOR[level]})`;
    fig.replaceChildren(document.createTextNode(pctTxt(pct)), el("small", " dari semua hari"));
    const yrs = span(b.record_years || "1999-2026");
    sentence.textContent = pct >= 1 ? `Kondisi ini lebih rawan banjir daripada hari mana pun dalam catatan unit ini tahun ${yrs}.`
      : `Kondisi ini lebih rawan banjir daripada ${pctTxt(pct)} hari dalam catatan unit ini tahun ${yrs}.`;
    reach.textContent = level === "Typical"
      ? `Sebagian besar hari seperti ini, tetapi tingkat Biasa bukan berarti aman: ${pctTxt(site.typical_share)} hari banjir yang terpetakan satelit terjadi pada hari bertingkat Biasa.`
      : `Dalam pengujian, ${pctTxt(site.reach[level])} hari banjir yang terpetakan satelit di Indonesia mencapai tingkat ${LV_NAME[level]} atau lebih.`;
    return level;
  };
  const level = show(x.rain7, x.rain30, x.soil);

  const facts = el("dl", null, "facts");
  const fact = (k, v) => facts.append(el("dt", k), el("dd", v));
  fact("Hujan 7 hari terakhir", `${nf.format(x.rain7)} mm`);
  fact("Hujan 30 hari terakhir", `${nf.format(x.rain30)} mm`);
  fact("Kebasahan tanah lapisan atas", `${nf.format(wetnessPct(b, x.soil))}% dari rentang unit ini`);
  fact("Luas unit", `${nf.format(areaOf(b))} km²`);
  fact("Cuaca", `${p.source === "era5" ? "Reanalisis ERA5" : "ECMWF IFS"} · ${b.points.length} titik`);
  fact("Rentang waktu", `${p.start} sampai ${p.end}`);

  const cv = el("canvas"); cv.id = "rain"; cv.setAttribute("role", "img"); cv.setAttribute("aria-label", "Hujan harian selama 30 hari; 7 hari terakhir ditandai");
  const cap = el("p", "Hujan harian, rata-rata unit; 7 hari terakhir berwarna lebih mencolok.", "note");

  const adjust = el("details"), sum = el("summary", "Ubah skenario ini");
  adjust.append(sum);
  const sliders = [["Hujan 7 hari terakhir", "mm", x.rain7, Math.max(b.r7_max, x.rain7)], ["Hujan 30 hari terakhir", "mm", x.rain30, Math.max(b.r30_max, x.rain30)], ["Kebasahan tanah lapisan atas", "%", wetnessPct(b, x.soil), 100]]
    .map(([label, unit, v, max], i) => {
      const box = el("div", null, "slider"), top = el("div", null, "top"), out = el("output"), s = el("input"), lab = el("label", label);
      s.type = "range"; s.min = 0; s.max = String(Math.ceil(max)); s.step = 1; s.value = String(Math.round(v));
      s.id = "s" + i; lab.htmlFor = s.id;
      top.append(lab, out); box.append(top, s); adjust.append(box);
      return { s, out, unit };
    });
  const onSlide = () => {
    sliders.forEach(({ s, out, unit }) => (out.textContent = `${s.value} ${unit}`));
    const r7 = +sliders[0].s.value, r30 = Math.max(+sliders[1].s.value, r7), w = +sliders[2].s.value / 100;
    show(r7, r30, b.s_lo + w * (b.s_hi - b.s_lo));
  };
  sliders.forEach(({ s }) => s.addEventListener("input", onSlide));
  sliders.forEach(({ s, out, unit }) => (out.textContent = `${s.value} ${unit}`));

  P.append(out, facts, cv, cap, adjust);
  drawRain(cv, x);
  return { slot, level };
}

function drawRain(cv, x) {
  const dpr = devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
  cv.width = W * dpr; cv.height = H * dpr;
  const g = cv.getContext("2d"); g.scale(dpr, dpr);
  const top = Math.max(10, ...x.rain), L = 50, B = 18, bw = (W - L) / x.rain.length;
  g.font = `11px ${css("--font")}`; g.fillStyle = css("--muted"); g.textAlign = "right";
  g.fillText(`${nf.format(top)} mm`, L - 4, 10); g.fillText("0", L - 4, H - B);
  g.strokeStyle = css("--line"); g.beginPath(); g.moveTo(L, H - B + 0.5); g.lineTo(W, H - B + 0.5); g.stroke();
  x.rain.forEach((v, i) => {
    g.fillStyle = i >= x.rain.length - 7 ? css("--bar-7") : css("--bar");
    const h = (H - B - 4) * v / top;
    g.fillRect(L + i * bw + 1, H - B - h, Math.max(1, bw - 2), h);
  });
  g.fillStyle = css("--muted"); g.textAlign = "left"; g.fillText(x.days[0].slice(5), L, H - 4);
  g.textAlign = "right"; g.fillText(x.days[x.days.length - 1].slice(5), W, H - 4);
}

// ---------- start: link parameters, or an inviting empty state ----------
const qs = new URLSearchParams(location.search);
if (qs.get("date")) { dateInput.value = qs.get("date"); hint(); }
if (qs.get("lat") && qs.get("lon")) choose(+qs.get("lat"), +qs.get("lon"));
else $("panel").replaceChildren(el("div", "Pilih sebuah unit", "place"),
  el("p", "Klik unit berwarna biru pada peta, atau cari tempat di atas. Hasilnya menunjukkan seberapa rawan banjir unit itu pada tanggal yang dipilih dibandingkan dengan setiap hari dalam catatan acuannya sendiri.", "sub"));
