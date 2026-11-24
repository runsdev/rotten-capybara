import { plan, requestUrl, inputsFrom, makeModel, features, percentile, levelOf, wetnessPct, findBasins, addDays,
         cellKey, cellPoints, localUrl, rain7From, rainShare, zoneLift } from "./whatif.js";

const $ = id => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
const nf = new Intl.NumberFormat("id", { maximumFractionDigits: 0 });
const f1 = v => v.toLocaleString("id", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const f3 = v => v.toLocaleString("id", { minimumFractionDigits: 3, maximumFractionDigits: 3 });
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
// the visitor's own date: toISOString() alone is the UTC date, a day behind before 07:00 WIB
const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
// above 99.5% show one decimal, and never round a value below 100% up to "100,0%"
const pctTxt = v => { const d = v >= 0.995 && v < 1 ? 1 : 0; return (d ? Math.min(v, 0.999) : v).toLocaleString("id", { style: "percent", minimumFractionDigits: d, maximumFractionDigits: d }); };
const dateTxt = s => new Date(s + "T00:00:00Z").toLocaleDateString("id", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
// level and island names are keys in the data; only what is shown is translated
const LV_NAME = { "Very high": "Sangat tinggi", "High": "Tinggi", "Elevated": "Agak tinggi", "Typical": "Biasa" };
const ISLAND = { "Sumatra": "Sumatera", "Java": "Jawa", "Bali & Nusa Tenggara": "Bali dan Nusa Tenggara" };

// Motion only animates. If its CDN cannot be reached the page works the same, without movement.
const load = f => fetch(f).then(r => { if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.json(); });
const [M, site, modelJson, geo, cells] = await Promise.all([
  import("https://cdn.jsdelivr.net/npm/motion@14.10.1/+esm").catch(() => null),
  ...["data/basins.json", "data/model.json", "data/basins.geojson", "data/cells.json"].map(load)])
  .then(d => { if (!window.L) throw new Error("Leaflet did not load"); return d; })
  .catch(e => { $("panel").replaceChildren(el("p", "Peta dan data unit tidak dapat dimuat. Periksa koneksi internet, lalu muat ulang halaman ini.", "error")); throw e; });
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches, still = !M || reduced;
const anim = (target, values, opts) => { if (!still) M.animate(target, values, opts); };
const SPRING = { type: "spring", bounce: 0.25, visualDuration: 0.5 };

const model = makeModel(modelJson), B = new Map(site.basins.map(b => [b.id, b]));
const island = b => ISLAND[b.island] || b.island;
const name = b => b.city ? `sekitar ${b.city} · ${island(b)}` : `${b.province} · ${island(b)}`;
const areaOf = b => 10 ** b.stat[0];                       // stat[0] is log10 of the unit's area in km2

// ---------- the scale: what each band of the percentage means (site/data/basins.json "bands") ----------
const R = Object.fromEntries(site.results.map(r => [r.method, r]));
const [P1, P2] = [...new Set(site.news.map(r => r.period))];
const N = (period, method) => site.news.find(r => r.period === period && r.method === method);
const span = p => p.replace(/[-–]/, " sampai ");          // "2002-2016" or "1999–2021" -> "2002 sampai 2016", for sentences
const short = p => p.replace("-", "–");                     // for the compact bar labels only
const TESTS = [["Satelit 2002–2016", site.bands.satellite], [`Berita ${short(P1)}`, site.bands[`news ${P1}`]], [`Berita ${short(P2)}`, site.bands[`news ${P2}`]]];
// 70% splits Biasa in two: below it, floods were rarer than on an average day in every test
const ZONES = [[0, 0.7, "--calm", "zona tenang"], [0.7, 0.8, "--typical", "sedikit di atas rata-rata"], [0.8, 0.95, "--elevated", ""],
               [0.95, 0.99, "--high", ""], [0.99, 1, "--vhigh", ""]].map(([lo, hi, color, tag]) => {
  const lifts = TESTS.map(([, t]) => zoneLift(t, lo, hi).lift);
  return { lo, hi, color, tag, level: levelOf(site.levels, lo), lifts, share: zoneLift(site.bands.satellite, lo, hi).share,
           min: Math.min(...lifts), max: Math.max(...lifts) };
});
const zoneOf = pct => ZONES.findLast(z => pct >= z.lo);
const rangeTxt = z => z.lo === 0 ? `< ${pctTxt(z.hi)}` : z.hi >= 1 ? `≥ ${pctTxt(z.lo)}` : `${pctTxt(z.lo)}–${pctTxt(z.hi)}`;
const meaning = z => {
  const where = z.lo === 0 ? `di bawah ${pctTxt(z.hi)}` : z.hi >= 1 ? `${pctTxt(z.lo)} ke atas` : `antara ${pctTxt(z.lo)} dan ${pctTxt(z.hi)}`;
  const times = `${f1(z.min)} sampai ${f1(z.max)} kali`;
  return z.max < 1 ? `Pada hari dengan skor ${where}, banjir tercatat hanya ${times} sesering hari rata-rata di unit yang sama: lebih jarang daripada biasanya.`
    : `Pada hari dengan skor ${where}, banjir tercatat ${times} lebih sering daripada hari rata-rata di unit yang sama.`;
};
const ABOUT = {
  "--calm": `Hari seperti ini umum. Banjir tetap mungkin terjadi: ${pctTxt(ZONES[0].share)} hari banjir yang terpetakan satelit jatuh di sini, kebanyakan karena hujan lokal di unit yang luas.`,
  "--typical": "Tingkatnya masih Biasa, tetapi kondisinya sudah sedikit lebih basah daripada kebanyakan hari di unit ini.",
  "--elevated": "Hujan atau tanah lebih basah daripada biasanya untuk unit ini. Hari seperti ini masuk 20% hari teratas.",
  "--high": "Hari seperti ini termasuk 5% hari paling rawan dalam catatan unit ini.",
  "--vhigh": "Hari seperti ini termasuk 1% hari paling rawan. Banjir besar karena hujan luas berhari-hari, seperti Kalimantan Selatan 2021 dan Siklon Senyar 2025, ada di sini.",
};

$("skala-lead").textContent = "Persentase membandingkan satu hari dengan semua hari dalam catatan acuan unit itu sendiri. 85% berarti hanya 15% hari dalam catatan unit itu yang terlihat lebih rawan banjir. Angka ini adalah peringkat, dan tidak menyatakan peluang terjadinya banjir. Untuk memberi arti, kami menghitung seberapa sering banjir benar-benar tercatat pada tiap rentang dalam tiga uji di Indonesia.";
const maxLift = Math.max(...ZONES.map(z => z.max));
ZONES.forEach(z => {
  const row = el("div", null, "card zone"); row.style.setProperty("--zone", `var(${z.color})`);
  const range = el("div", rangeTxt(z), "range"); if (z.color === "--vhigh") range.style.color = "#fff";
  const text = el("div"), h = el("h3", LV_NAME[z.level]);
  if (z.tag) h.append(el("small", z.tag));
  text.append(h, el("p", `${ABOUT[z.color]} ${meaning(z)}`));
  const lifts = el("div", null, "lifts");
  TESTS.forEach(([label], i) => {
    const line = el("div", null, "lift"), box = el("div", null, "barbox"), bar = el("i");
    box.style.setProperty("--one", `${100 / maxLift}%`);
    bar.style.width = `${100 * z.lifts[i] / maxLift}%`;
    box.append(bar); line.append(el("span", label), box, el("b", `${f1(z.lifts[i])}×`)); lifts.append(line);
  });
  row.append(range, text, lifts); $("scale").append(row);
});
$("legend").append(el("span", "Batang: berapa kali banjir tercatat dibandingkan hari rata-rata unit yang sama. Garis putus-putus = 1× (rata-rata)."));
$("skala-note").textContent = `Dihitung dari ${nf.format(site.bands.satellite.flood_days)} hari banjir yang terpetakan satelit dan ${nf.format(site.bands[`news ${P1}`].flood_days + site.bands[`news ${P2}`].flood_days)} hari banjir yang diberitakan (scripts/level_bands.py). Angka untuk berita ${span(P2)} lebih kecil karena catatannya padat: banjir tercatat pada ${pctTxt(site.bands[`news ${P2}`].base_rate)} dari semua hari, jadi ruang di atas rata-rata lebih sempit. Batas tingkat (80%, 95%, 99%) sama dengan yang diuji di notebook; batas 70% hanya membagi tingkat Biasa menjadi dua.`;
if (!still) {
  const rows = document.querySelectorAll("#scale .zone"), fills = document.querySelectorAll("#scale .barbox i");
  rows.forEach(r => (r.style.opacity = 0)); fills.forEach(f => (f.style.transform = "scaleX(0)"));   // hidden until scrolled to
  M.inView("#scale", () => {
    M.animate(rows, { opacity: [0, 1], y: [16, 0] }, { duration: 0.35, delay: M.stagger(0.06) });
    M.animate(fills, { scaleX: [0, 1] }, { ...SPRING, delay: M.stagger(0.03, { startDelay: 0.15 }) });
  }, { amount: 0.2 });
}

// ---------- hero numbers ----------
const STATS = [[site.n_train_floods, "hari banjir terpetakan satelit untuk belajar"], [site.basins.length, "unit hidrologi di Indonesia"],
               [N(P1, "model").flood_days + N(P2, "model").flood_days, "hari banjir dari berita untuk menguji"]];
STATS.forEach(([n, label]) => {
  const s = el("div", null, "stat"), b = el("b", nf.format(n)); s.append(b, document.createTextNode(` ${label}`)); $("stats").append(s);
  if (!still) M.animate(0, n, { duration: 1.2, ease: "easeOut", onUpdate: v => (b.textContent = nf.format(v)) });
});

// ---------- notes ----------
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
const map = L.map("map", { zoomSnap: 0.5, minZoom: 3.5, zoomAnimation: !reduced, fadeAnimation: !reduced, markerZoomAnimation: !reduced, inertia: !reduced }).fitBounds([[-11, 95], [6, 141]]);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 12, attribution: "© kontributor OpenStreetMap" }).addTo(map);
const styleOf = f => ({ color: f.properties.ok ? css("--basin") : css("--off"), weight: 1, fillOpacity: f.properties.ok ? 0.16 : 0.1, fillColor: f.properties.ok ? css("--basin") : css("--off") });
const layers = new Map();
const geoLayer = L.geoJSON(geo, { style: styleOf, onEachFeature: (f, layer) => layers.set(f.properties.id, layer) }).addTo(map);
let marker = null, selected = null, point = null;
map.on("click", e => { setChip(null); choose(e.latlng.lat, e.latlng.lng); });
const flyTo = (lat, lon) => map.flyTo([lat, lon], Math.max(map.getZoom(), 7.5), reduced ? { animate: false } : { duration: 1.1 });

// ---------- controls ----------
const dateInput = $("date");
dateInput.min = "1950-02-01"; dateInput.max = addDays(today(), 9); dateInput.value = today();
const hint = () => {
  const p = plan(dateInput.value, today());
  $("source-hint").textContent = !p ? "Pilih tanggal paling jauh sembilan hari ke depan." : p.source === "era5" ? "Cuaca: reanalisis ERA5" : "Cuaca: prakiraan dan analisis ECMWF IFS";
};
dateInput.addEventListener("change", () => { setChip(null); hint(); if (selected) run(); });
$("today").addEventListener("click", () => { setChip(null); dateInput.value = today(); hint(); if (selected) run(); });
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
        b.addEventListener("click", () => { list.hidden = true; $("q").value = x.name; setChip(null); flyTo(x.latitude, x.longitude); choose(x.latitude, x.longitude); });
        const li = el("li"); li.append(b); list.append(li);
      });
      if (!list.children.length) searchNote("Tidak ada tempat di Indonesia dengan nama itu. Coba ejaan lain, atau klik langsung di peta.");
      anim(list, { opacity: [0, 1], y: [-6, 0] }, { duration: 0.18 });
    } catch { searchNote("Pencarian tempat sedang tidak tersedia. Klik langsung di peta untuk memilih tempat."); }
  }, 300);
});
// Escape or a click anywhere else closes the list
$("search").addEventListener("keydown", e => { if (e.key === "Escape" && !list.hidden) { list.hidden = true; $("q").focus(); } });
document.addEventListener("click", e => { if (!$("search").contains(e.target)) list.hidden = true; });

// well-known floods: one click sets the place and the date (the site scores that one date, the notebook the best of ±3 days)
const chips = [...site.known_floods].sort((a, c) => c.date.localeCompare(a.date)).map(k => {
  const c = el("button", k.nama, "chip"); c.type = "button"; c.setAttribute("aria-pressed", "false");
  c.title = `${k.nama}: ${dateTxt(k.date)}`;
  c.addEventListener("click", () => {
    setChip(c); dateInput.value = k.date; hint(); flyTo(k.lat, k.lon); choose(k.lat, k.lon);
  });
  if (!still) M.press(c, t => { M.animate(t, { scale: 0.93 }, { duration: 0.1 }); return () => M.animate(t, { scale: 1 }, SPRING); });
  $("chips").append(c);
  return c;
});
function setChip(active) { chips.forEach(c => c.setAttribute("aria-pressed", String(c === active))); }

// ---------- prediction ----------
function choose(lat, lon) {
  if (marker) marker.remove();
  marker = L.marker([lat, lon], { icon: L.divIcon({ className: "ping", html: "<span></span>", iconSize: [16, 16], iconAnchor: [8, 8] }), keyboard: false, interactive: false }).addTo(map);
  const hits = findBasins(geo, lon, lat);
  if (selected) geoLayer.resetStyle(layers.get(selected.id));
  selected = null;
  const P = $("panel"); P.replaceChildren();
  if (!hits.length) return P.append(el("p", "Titik itu berada di luar unit hidrologi Indonesia yang dipetakan. Coba pilih titik di daratan Indonesia.", "sub"));
  // units nest (each includes everything upstream): take the smallest one that holds the point
  const ready = hits.filter(h => h.ok && B.has(h.id)).map(h => B.get(h.id)).sort((a, c) => a.stat[0] - c.stat[0]);
  if (!ready.length) return P.append(el("p", "Unit ini belum tersedia: riwayat cuacanya belum dihitung. Unit berwarna biru sudah bisa dipakai.", "sub"));
  selected = ready[0]; point = { lat, lon };
  layers.get(selected.id)?.setStyle({ weight: 3 }).bringToFront();
  run();
}

let runId = 0;
async function run() {
  const b = selected, date = dateInput.value, p = plan(date, today()), id = ++runId;
  history.replaceState(null, "", `?lat=${point.lat.toFixed(3)}&lon=${point.lon.toFixed(3)}&date=${date}`);
  const P = $("panel"); P.replaceChildren(el("div", name(b), "place"));
  if (!p) return P.append(el("p", "Pilih tanggal paling jauh sembilan hari ke depan.", "error"));
  const loading = el("div", null, "skeleton");
  loading.append(el("p", `Mengambil data cuaca 30 hari untuk ${b.points.length} titik di unit ini…`, "sub"));
  ["60%", "100%", "85%", "70%"].forEach(w => { const i = el("i"); i.style.width = w; loading.append(i); });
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
    anim(slot, { opacity: [0, 1], y: [6, 0] }, { duration: 0.3 });
  } catch { /* the unit's result stands on its own */ }
}

// display position on the gauge: the top bands are stretched so 99–100% stays visible
const STOPS = [[0, 0], [0.7, 0.42], [0.8, 0.56], [0.95, 0.78], [0.99, 0.9], [1, 1]];
const gaugePos = p => {
  p = Math.min(Math.max(p, 0), 1);
  let i = 1; while (STOPS[i][0] < p) i++;
  const [a, u] = STOPS[i - 1], [c, v] = STOPS[i];
  return u + (v - u) * (p - a) / (c - a);
};

function gauge() {
  const box = el("div", null, "gauge"), inner = el("div", null, "in"), track = el("div", null, "track"), rail = el("div", null, "rail"), ticks = el("div", null, "ticks");
  box.setAttribute("aria-hidden", "true");
  const segs = ZONES.map(z => { const s = el("span"); s.style.width = `${100 * (gaugePos(z.hi) - gaugePos(z.lo))}%`; s.style.background = `var(${z.color})`; track.append(s); return s; });
  rail.append(el("span", null, "pin"));
  STOPS.forEach(([v, pos]) => { const t = el("span", String(Math.round(v * 100))); t.style.left = `${pos * 100}%`; ticks.append(t); });
  inner.append(track, rail); box.append(inner, ticks);
  return { box, set: (p, z) => { rail.style.transform = `translateX(${gaugePos(p) * 100}%)`; segs.forEach((s, i) => s.classList.toggle("on", ZONES[i] === z)); } };
}

function render(b, p, x) {
  const P = $("panel");
  const head = el("div"); head.append(el("div", name(b), "place"), el("div", `Unit ${nf.format(areaOf(b))} km² · ${dateTxt(p.end)}`, "sub"));
  const line = el("div", null, "scoreline"), badge = el("div", null, "badge"), dot = el("span", null, "dot"), lvt = el("span"), mine = el("span", null, "mine");
  badge.append(dot, lvt, mine);
  const fig = el("div", null, "figure"), num = el("span", "0%");
  fig.append(num, el("small", "dari semua hari"));
  line.append(badge, fig);
  const g = gauge(), sentence = el("p", null, "sub"), mean = el("p", null, "meaning"), reach = el("p", null, "note"), slot = el("p", null, "local");

  // one value drives the number and the pin, so they move together and a new value interrupts the old smoothly
  let shown = 0, tween = null, lastZone = null;
  const paint = v => { shown = v; num.textContent = pctTxt(Math.min(Math.max(v, 0), 1)); g.set(v, zoneOf(Math.min(Math.max(v, 0), 1))); };
  const moveTo = pct => {
    if (still) return paint(pct);
    tween?.stop();
    tween = M.animate(shown, pct, { ...SPRING, onUpdate: paint });
  };
  const show = (rain7, rain30, soil, scenario) => {
    const { pct, level } = result(b, rain7, rain30, soil), z = zoneOf(pct);
    lvt.textContent = LV_NAME[level] + (z.tag ? ` · ${z.tag}` : "");
    mine.textContent = scenario ? "skenario Anda" : "";
    dot.style.background = `var(${z.color})`;
    mean.style.setProperty("--zone", `var(${z.color})`);
    moveTo(pct);
    if (z !== lastZone) { anim(badge, { scale: [0.88, 1] }, { type: "spring", bounce: 0.5, visualDuration: 0.35 }); lastZone = z; }
    layers.get(b.id)?.setStyle({ fillColor: css(z.color), color: css(z.color), fillOpacity: 0.45, weight: 3 });
    const yrs = span(b.record_years || "1999-2026");
    sentence.textContent = pct >= 1 ? `Kondisi ini lebih rawan banjir daripada hari mana pun dalam catatan unit ini tahun ${yrs}.`
      : `Kondisi ini lebih rawan banjir daripada ${pctTxt(pct)} hari dalam catatan unit ini tahun ${yrs}.`;
    mean.replaceChildren(el("strong", "Artinya: "), document.createTextNode(meaning(z)));
    reach.textContent = level === "Typical"
      ? `Tingkat Biasa tidak berarti aman: ${pctTxt(site.typical_share)} hari banjir yang terpetakan satelit terjadi pada hari bertingkat Biasa.`
      : `Dalam pengujian, ${pctTxt(site.reach[level])} hari banjir yang terpetakan satelit di Indonesia mencapai tingkat ${LV_NAME[level]} atau lebih.`;
    return level;
  };

  const tiles = el("div", null, "tiles");
  const tile = (k, v) => { const t = el("div", null, "tile"); t.append(el("div", k, "k"), el("div", v, "v")); tiles.append(t); };
  tile("Hujan 7 hari", `${nf.format(x.rain7)} mm`);
  tile("Hujan 30 hari", `${nf.format(x.rain30)} mm`);
  tile("Kebasahan tanah", `${nf.format(wetnessPct(b, x.soil))}% rentang unit`);
  tile("Luas unit", `${nf.format(areaOf(b))} km²`);
  tile("Cuaca", `${p.source === "era5" ? "ERA5" : "ECMWF IFS"} · ${b.points.length} titik`);
  tile("Rentang", `${p.start.slice(5)} → ${p.end.slice(5)}`);

  const chart = el("div", null, "chart"), chead = el("div", null, "chart-head"), readout = el("span", `Puncak ${nf.format(Math.max(...x.rain))} mm/hari`);
  chead.append(el("span", "Hujan harian, rata-rata unit"), readout);
  const bars = el("div", null, "bars"), top = Math.max(10, ...x.rain);
  bars.setAttribute("role", "img"); bars.setAttribute("aria-label", "Hujan harian selama 30 hari; 7 hari terakhir berwarna lebih mencolok");
  const barEls = x.rain.map((v, i) => {
    const s = el("span", null, i >= x.rain.length - 7 ? "last7" : null); s.style.setProperty("--h", `${100 * v / top}%`);
    s.title = `${dateTxt(x.days[i])}: ${nf.format(v)} mm`; bars.append(s); return s;
  });
  bars.addEventListener("pointerover", e => { const i = barEls.indexOf(e.target); if (i >= 0) readout.textContent = `${dateTxt(x.days[i])}: ${nf.format(x.rain[i])} mm`; });
  bars.addEventListener("pointerleave", () => (readout.textContent = `Puncak ${nf.format(Math.max(...x.rain))} mm/hari`));
  const axis = el("div", null, "axis"); axis.append(el("span", dateTxt(x.days[0])), el("span", "7 hari terakhir lebih mencolok"), el("span", dateTxt(x.days[x.days.length - 1])));
  chart.append(chead, bars, axis);

  const play = el("div", null, "play"), phead = el("div", null, "play-head"), reset = el("button", "Kembalikan", "btn small");
  reset.type = "button"; reset.hidden = true;
  phead.append(el("h3", "Main-main dengan skenario"), reset);
  play.append(phead, el("p", "Geser untuk melihat bagaimana hujan dan tanah yang lebih basah mengubah tingkatnya.", "note"));
  const start = [x.rain7, x.rain30, wetnessPct(b, x.soil)];
  const sliders = [["Hujan 7 hari terakhir", "mm", Math.max(b.r7_max, x.rain7)], ["Hujan 30 hari terakhir", "mm", Math.max(b.r30_max, x.rain30)], ["Kebasahan tanah lapisan atas", "%", 100]]
    .map(([label, unit, max], i) => {
      const box = el("div", null, "slider"), top = el("div", null, "top"), out = el("output"), s = el("input"), lab = el("label", label);
      s.type = "range"; s.min = 0; s.max = String(Math.ceil(max)); s.step = 1; s.value = String(Math.round(start[i]));
      s.id = "s" + i; lab.htmlFor = s.id;
      top.append(lab, out); box.append(top, s); play.append(box);
      return { s, out, unit };
    });
  const label = () => sliders.forEach(({ s, out, unit }) => (out.textContent = `${s.value} ${unit}`));
  const onSlide = () => {
    label();
    const r7 = +sliders[0].s.value, r30 = Math.max(+sliders[1].s.value, r7), w = +sliders[2].s.value / 100;
    show(r7, r30, b.s_lo + w * (b.s_hi - b.s_lo), true);
    reset.hidden = false;
  };
  sliders.forEach(({ s }) => s.addEventListener("input", onSlide));
  reset.addEventListener("click", () => {
    sliders.forEach(({ s }, i) => (s.value = String(Math.round(start[i]))));
    label(); show(x.rain7, x.rain30, x.soil, false); reset.hidden = true;
  });
  label();

  const score = el("div"); score.style.display = "grid"; score.style.gap = "0.6rem";
  score.append(line, g.box, sentence);
  P.replaceChildren(head, score, mean, reach, slot, tiles, chart, play);
  const level = show(x.rain7, x.rain30, x.soil, false);
  anim([...P.children], { opacity: [0, 1], y: [10, 0] }, { duration: 0.3, delay: M?.stagger(0.04) });
  anim(barEls, { scaleY: [0, 1] }, { ...SPRING, delay: M?.stagger(0.012, { startDelay: 0.15 }) });
  return { slot, level };
}

// ---------- start: link parameters, or an inviting empty state ----------
const qs = new URLSearchParams(location.search);
if (qs.get("date")) { dateInput.value = qs.get("date"); hint(); }
if (qs.get("lat") && qs.get("lon")) { map.setView([+qs.get("lat"), +qs.get("lon")], 7.5); choose(+qs.get("lat"), +qs.get("lon")); }
else {
  const box = el("div", null, "empty"), steps = el("ol", null, "steps");
  [["1", "Pilih tempat", "Klik unit berwarna biru di peta, cari nama tempat, atau pilih salah satu banjir terkenal di atas."],
   ["2", "Pilih tanggal", "Tanggalnya bisa dari 1950 sampai sembilan hari ke depan."],
   ["3", "Baca dan mainkan", "Lihat persentase dan artinya, lalu geser skenario hujan dan tanah sendiri."]].forEach(([n, t, d]) => {
    const li = el("li"), txt = el("div"); txt.append(el("strong", t), el("div", d, "sub")); li.append(el("b", n), txt); steps.append(li);
  });
  box.append(el("div", "Mulai di sini", "place"), steps);
  $("panel").replaceChildren(box);
  anim([...steps.children], { opacity: [0, 1], x: [-10, 0] }, { duration: 0.3, delay: M?.stagger(0.08, { startDelay: 0.2 }) });
}
