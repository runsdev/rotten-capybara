import { plan, planSeries, requestUrl, seriesFrom, scoredDays, inputsAt, inputsFrom, makeModel, features, percentile, levelOf,
         wetnessPct, findBasins, addDays, cellKey, cellPoints, localUrl, rain7From, rainShare, zoneLift } from "./whatif.js";

const $ = id => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
const nf = new Intl.NumberFormat("id", { maximumFractionDigits: 0 });
const f1 = v => v.toLocaleString("id", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const f3 = v => v.toLocaleString("id", { minimumFractionDigits: 3, maximumFractionDigits: 3 });
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const cap = s => s[0].toUpperCase() + s.slice(1);
// a box that scrolls sideways on this screen gets a Tab stop and a name; one that fits gets neither
const scrollable = (e, label) => {
  const on = e.scrollWidth > e.clientWidth + 1;
  e.toggleAttribute("tabindex", on); if (on) e.tabIndex = 0;
  if (on) { e.setAttribute("role", "region"); e.setAttribute("aria-label", label); } else { e.removeAttribute("role"); e.removeAttribute("aria-label"); }
};
// one short sentence per settled result, never the intermediate numbers of an animation
const announce = t => { const s = $("status"); s.textContent = ""; setTimeout(() => (s.textContent = t), 60); };
// the visitor's own date: toISOString() alone is the UTC date, a day behind before 07:00 WIB
const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
// above 99.5% show one decimal, and never round a value below 100% up to "100,0%"
const pctTxt = v => { const d = v >= 0.995 && v < 1 ? 1 : 0; return (d ? Math.min(v, 0.999) : v).toLocaleString("id", { style: "percent", minimumFractionDigits: d, maximumFractionDigits: d }); };
// a unit's rank never shows a level boundary it has not reached: 0,7996 reads "79%" next to Biasa, not "80%"
const rankTxt = v => { for (const t of [0.7, 0.8, 0.95, 0.99]) if (v < t && v >= t - 0.005) return pctTxt(t - 0.01); return pctTxt(v); };
const dateTxt = s => new Date(s + "T00:00:00Z").toLocaleDateString("id", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
// level and island names are keys in the data; only what is shown is translated
const LV_NAME = { "Very high": "Sangat tinggi", "High": "Tinggi", "Elevated": "Agak tinggi", "Typical": "Biasa" };
const ISLAND = { "Sumatra": "Sumatera", "Java": "Jawa", "Bali & Nusa Tenggara": "Bali dan Nusa Tenggara" };
const TIMELINE = 60;                                        // days on the timeline at most

const loadFail = () => $("panel").replaceChildren(el("p", "Peta dan data unit tidak dapat dimuat. Periksa koneksi internet, lalu muat ulang halaman ini.", "error"));
if (!window.L) { loadFail(); throw new Error("Leaflet did not load"); }
const motionQuery = matchMedia("(prefers-reduced-motion: reduce)");
let reduced = motionQuery.matches;
motionQuery.addEventListener?.("change", e => (reduced = e.matches));

// the basemap draws at once; the units, the chips and the notes follow when the data files arrive
const map = L.map("map", { zoomSnap: 0.5, minZoom: 3.5, zoomAnimation: !reduced, fadeAnimation: !reduced, markerZoomAnimation: !reduced, inertia: !reduced, zoomControl: false })
  .fitBounds([[-11, 95], [6, 141]]);
L.control.zoom({ zoomInTitle: "Perbesar", zoomOutTitle: "Perkecil" }).addTo(map);
map.attributionControl.setPrefix(false);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 12, attribution: "© kontributor OpenStreetMap" }).addTo(map);

const load = f => fetch(f).then(r => { if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.json(); });
const [site, modelJson, geo, cells] = await Promise.all(["data/basins.json", "data/model.json", "data/basins.geojson", "data/cells.json"].map(load))
  .catch(e => { loadFail(); throw e; });

const model = makeModel(modelJson), B = new Map(site.basins.map(b => [b.id, b]));
const island = b => ISLAND[b.island] || b.island;
const name = b => b.city ? `sekitar ${b.city}, ${island(b)}` : `${b.province}, ${island(b)}`;
const areaOf = b => 10 ** b.stat[0];                       // stat[0] is log10 of the unit's area in km2

// ---------- the scale: what each band of the percentage means (site/data/basins.json "bands") ----------
const R = Object.fromEntries(site.results.map(r => [r.method, r]));
const [P1, P2] = [...new Set(site.news.map(r => r.period))];
const N = (period, method) => site.news.find(r => r.period === period && r.method === method);
const span = p => p.replace(/[-–]/, " sampai ");          // "2002-2016" or "1999–2021" -> "2002 sampai 2016"
const TESTS = [["Satelit 2002-2016", site.bands.satellite], [`Berita ${P1}`, site.bands[`news ${P1}`]], [`Berita ${P2}`, site.bands[`news ${P2}`]]];
// 70% splits Biasa in two: below it, floods were rarer than on an average day in every test
const ZONES = [[0, 0.7, "--calm", "zona tenang"], [0.7, 0.8, "--typical", "sedikit di atas rata-rata"], [0.8, 0.95, "--elevated", ""],
               [0.95, 0.99, "--high", ""], [0.99, 1, "--vhigh", ""]].map(([lo, hi, color, tag]) => {
  const lifts = TESTS.map(([, t]) => zoneLift(t, lo, hi).lift);
  return { lo, hi, color, tag, level: levelOf(site.levels, lo), lifts, share: zoneLift(site.bands.satellite, lo, hi).share,
           min: Math.min(...lifts), max: Math.max(...lifts) };
});
const zoneOf = pct => ZONES.findLast(z => pct >= z.lo);
// a zone's fill, the text color that reads on it, and the hollow box for the calmest zone (level never by color alone)
const ZONE_INK = { "--high": "#ffffff", "--vhigh": "#ffffff" };
const paintZone = (e, z) => {
  e.style.setProperty("--zone", `var(${z.color})`);
  e.style.setProperty("--zone-ink", ZONE_INK[z.color] || "var(--ink)");
  e.classList.toggle("hollow", z.color === "--calm");
};
const rangeTxt = z => z.lo === 0 ? `< ${pctTxt(z.hi)}` : z.hi >= 1 ? `≥ ${pctTxt(z.lo)}` : `${pctTxt(z.lo)}–${pctTxt(z.hi)}`;
const zoneWords = z => z.lo === 0 ? `di bawah ${pctTxt(z.hi)}` : z.hi >= 1 ? `${pctTxt(z.lo)} ke atas` : `${pctTxt(z.lo)} sampai ${pctTxt(z.hi)}`;
// running sentences write "persen", as Indonesian newsrooms do; the big figure, charts, tables and labels keep "%"
const persen = v => pctTxt(v).replace("%", " persen");
const rankPersen = v => rankTxt(v).replace("%", " persen");
const zoneProse = z => { const n = v => pctTxt(v).replace("%", ""); return z.lo === 0 ? `di bawah ${n(z.hi)} persen` : z.hi >= 1 ? `${n(z.lo)} persen ke atas` : `${n(z.lo)} sampai ${n(z.hi)} persen`; };
const meaning = z => {
  const times = `${f1(z.min)} sampai ${f1(z.max)} kali`;
  return z.max < 1 ? `Pada hari dengan peringkat ${zoneProse(z)}, banjir tercatat hanya ${times} sesering pada hari rata-rata, jadi lebih jarang daripada biasanya.`
    : `Pada hari dengan peringkat ${zoneProse(z)}, banjir tercatat ${times} lebih sering daripada pada hari rata-rata di unit yang sama.`;
};
const ABOUT = {
  "--calm": `Hari seperti ini umum, tetapi banjir tetap bisa terjadi. Sebanyak ${persen(ZONES[0].share)} hari banjir yang terpetakan satelit jatuh di rentang ini, terutama karena hujan lokal di unit yang luas.`,
  "--typical": "Tingkatnya masih Biasa, tetapi kondisinya sudah sedikit lebih basah daripada kebanyakan hari di unit ini.",
  "--elevated": "Hujan atau tanah lebih basah daripada biasanya untuk unit ini. Hari seperti ini masuk 20 persen hari paling rawan dalam catatan unit ini.",
  "--high": "Hari seperti ini termasuk 5 persen hari paling rawan dalam catatan unit ini.",
  "--vhigh": "Hari seperti ini termasuk 1 persen hari paling rawan dalam catatan unit ini. Banjir besar akibat hujan luas berhari-hari, seperti di Kalimantan Selatan pada 2021 dan saat Siklon Senyar pada 2025, masuk rentang ini.",
};

$("skala-lead").textContent = "Persentase membandingkan satu hari dengan semua hari dalam catatan unit itu sendiri. Angka 85 persen berarti hanya 15 persen hari dalam catatan itu yang lebih rawan banjir. Angka ini peringkat, bukan peluang terjadinya banjir. Untuk memberi arti pada setiap rentang, kami menghitung seberapa sering banjir benar-benar tercatat di rentang itu dalam tiga uji di Indonesia.";
const maxLift = Math.max(...ZONES.map(z => z.max));
ZONES.forEach(z => {
  const row = el("div", null, "zone"), range = el("div", rangeTxt(z), "range");
  paintZone(range, z);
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
$("legend").textContent = "Panjang batang menunjukkan seberapa sering banjir tercatat dibandingkan dengan hari rata-rata di unit yang sama, untuk tiap uji. Garis titik-titik menandai 1 kali, sama dengan rata-rata.";
$("skala-note").textContent = `Diolah dari ${nf.format(site.bands.satellite.flood_days)} hari banjir yang terpetakan satelit (DELUGE) dan ${nf.format(site.bands[`news ${P1}`].flood_days + site.bands[`news ${P2}`].flood_days)} hari banjir yang diberitakan media (Groundsource), dengan skrip scripts/level_bands.py. Angka berita ${span(P2)} lebih kecil karena catatannya padat. Dalam catatan itu, banjir tercatat pada ${persen(site.bands[`news ${P2}`].base_rate)} dari semua hari, jadi ruang di atas rata-rata lebih sempit. Batas tingkat 80, 95 dan 99 persen sama dengan yang diuji di notebook. Batas 70 persen hanya membagi tingkat Biasa menjadi dua.`;

// the timeline legend: the same five zones
ZONES.forEach(z => { const li = el("li"), sw = el("span", null, "swatch"); sw.setAttribute("aria-hidden", "true"); paintZone(sw, z); li.append(sw, `${LV_NAME[z.level]}, ${zoneWords(z)}`); $("tl-legend").append(li); });

// ---------- hero numbers ----------
[[site.n_train_floods, "hari banjir di luar Indonesia yang dipetakan satelit, bahan latih model"], [site.basins.length, "unit hidrologi di Indonesia yang tercakup"],
 [N(P1, "model").flood_days + N(P2, "model").flood_days, "hari banjir yang diberitakan media di Indonesia, bahan uji model"]].forEach(([n, label]) => {
  const s = el("div", null, "stat"); s.append(el("b", nf.format(n)), label); $("stats").append(s);
});

// ---------- notes ----------
const areas = site.basins.map(areaOf).sort((a, c) => a - c), medianArea = Math.round(areas[areas.length >> 1] / 100) * 100;
const tested = site.basins.filter(b => b.tested).length;
$("nut").textContent = `Banjir adalah bencana yang paling sering terjadi di Indonesia. Namun, model banjir berbasis AI di tingkat dunia belajar dari data pos duga air yang terbuka, dan dari 19.981 pos dalam data itu, tidak satu pun berada di Indonesia. Karena itu kami melatih model tanpa pos duga air, dengan ${nf.format(site.n_train_floods)} hari banjir yang terpetakan satelit di luar Indonesia. Saat diuji pada ${nf.format(site.bands.satellite.flood_days)} hari banjir terpetakan satelit dan ${nf.format(N(P1, "model").flood_days + N(P2, "model").flood_days)} hari banjir yang diberitakan media di Indonesia, model ini memeringkat hari banjir jauh di atas tebakan acak. Sebagian kemampuan itu datang dari pola musim.`;
// honesty first; each note opens with a short bold head
[
  ["Peringkat, bukan peluang.", `Hasilnya adalah peringkat seberapa rawan banjir suatu kondisi, bukan peluang terjadinya banjir, dan bukan peringatan. Tingkat Biasa tidak berarti aman, karena ${persen(site.typical_share)} hari banjir yang terpetakan satelit terjadi pada hari bertingkat Biasa. Dalam keadaan darurat, ikuti arahan BMKG dan BNPB.`],
  ["Model.", `Model belajar dari ${nf.format(site.n_train_floods)} hari ketika satelit memetakan banjir sungai di luar Indonesia. Model membaca hujan 7 hari dan 30 hari terakhir serta kelembapan tanah lapisan atas, masing-masing dibandingkan dengan catatan unit itu sendiri. Luas, iklim, kemiringan dan ketinggian unit juga ikut menjadi masukan. Jenis modelnya pengklasifikasi gradient boosting.`],
  ["Diuji di Indonesia.", `Model diuji dua kali di Indonesia, pada banjir yang tidak pernah dilihatnya saat pelatihan. Pada ${nf.format(site.bands.satellite.flood_days)} hari banjir yang terpetakan satelit, rata-rata hari banjir berperingkat lebih tinggi daripada ${persen(R.model["mean rank"])} hari lain di unitnya, dan ${persen(R.model["top 5%"])} di antaranya masuk 5 persen hari teratas unitnya. Pada banjir yang diberitakan media (Groundsource), ROC AUC dalam unit mencapai ${f3(N(P1, "model").auc)} untuk ${nf.format(N(P1, "model").flood_days)} hari banjir tahun ${span(P1)} dan ${f3(N(P2, "model").auc)} untuk ${nf.format(N(P2, "model").flood_days)} hari banjir tahun ${span(P2)}. ROC AUC mengukur seberapa sering hari banjir mendapat skor lebih tinggi daripada hari tanpa banjir di unit yang sama. Nilai 0,5 setara dengan tebakan acak.`],
  ["Peran musim.", `Sebagian kemampuan itu datang dari musim. Pada uji satelit, model belum jelas lebih baik daripada skor yang hanya tahu tanggal (${f3(R.model["mean rank"])} berbanding ${f3(R["calendar only"]["mean rank"])}). Pada uji berita, skor kalender itu hanya ${f3(N(P1, "calendar only").auc)} dan ${f3(N(P2, "calendar only").auc)}, dan di sini model jelas lebih baik. Di Indonesia, model terlatih juga sama baiknya dengan tiga sinyal masukannya yang dijumlahkan begitu saja tanpa pelatihan (${f3(R["sum of the three signals"]["mean rank"])}, ${f3(N(P1, "sum of the three signals").auc)} dan ${f3(N(P2, "sum of the three signals").auc)}).`],
  ["Sumber cuaca.", `Cuaca sebuah unit adalah rata-rata dari paling banyak sembilan titik di dalamnya. Tanggal yang sudah lewat lebih dari lima hari memakai reanalisis ERA5, keluarga data yang dipelajari model. Tanggal terbaru dan mendatang memakai prakiraan ECMWF IFS. Dibandingkan dengan data uji, masukan ini memberi tingkat yang sama pada ${persen(site.agreement.era5)} hari dengan ERA5 dan pada ${persen(site.agreement.ifs)} hari dengan IFS. Kemampuan model untuk tanggal sampai sembilan hari ke depan belum pernah diuji.`],
  ["Hujan lokal.", `Rata-rata sebuah unit yang luas bisa menyembunyikan hujan lokal. Karena itu hasil juga menampilkan hujan 7 hari pada sel grid ERA5 berukuran 28 km di titik yang dipilih. Dalam uji pada banjir yang diberitakan, hujan lokal saja tidak memeringkat hari banjir lebih baik daripada skor unit (${f3(site.local_test[P1].cell)} berbanding ${f3(site.local_test[P1].unit)} pada ${span(P1)}, dan ${f3(site.local_test[P2].cell)} berbanding ${f3(site.local_test[P2].unit)} pada ${span(P2)}). Jadi tingkat kerawanan tetap dihitung untuk unit, dan hujan lokal menjadi keterangan tambahan.`],
  ["Skala unit.", `Penilaian berlaku untuk seluruh unit, bukan untuk satu jalan atau satu kampung. Median luas unit ${nf.format(medianArea)} km². Model tidak mengetahui drainase, bendungan, pasang laut atau ukuran sungai, dan tidak memprakirakan ke mana air akan mengalir.`],
  ["Cakupan.", `Situs ini mencakup ${site.basins.length} dari 231 unit hidrologi di Indonesia. Sebanyak ${tested} unit yang banjirnya terpetakan satelit antara 2002 dan 2016 dipakai untuk menguji model. Sisanya, ${site.basins.length - tested} unit, tidak punya banjir terpetakan untuk pengujian, tetapi dihitung dengan cara yang sama. Catatan acuan tiap unit (1999 sampai 2021) berasal dari arsip Open-Meteo, sumber yang sama dengan cuaca langsung.`],
].forEach(([head, t]) => { const li = el("li"); li.append(el("b", head), ` ${t}`); $("notes").append(li); });

// ---------- map ----------
const styleOf = f => ({ color: f.properties.ok ? css("--basin") : css("--off"), weight: 1.5, fillOpacity: f.properties.ok ? 0.14 : 0.08, fillColor: f.properties.ok ? css("--basin") : css("--off") });
const layers = new Map();
const geoLayer = L.geoJSON(geo, { style: styleOf, onEachFeature: (f, layer) => layers.set(f.properties.id, layer) }).addTo(map);
let marker = null, selected = null, point = null;
map.on("click", e => { setChip(null); qIn.value = ""; choose(e.latlng.lat, e.latlng.lng, true); });
// keyboard: the arrow keys pan (Leaflet's own), Enter or Space picks the unit under the crosshair at the centre
$("map").addEventListener("keydown", e => {
  if ((e.key === "Enter" || e.key === " ") && e.target === $("map")) { e.preventDefault(); const c = map.getCenter(); setChip(null); qIn.value = ""; choose(c.lat, c.lng, true); }
});
const flyTo = (lat, lon) => map.flyTo([lat, lon], Math.max(map.getZoom(), 7.5), reduced ? { animate: false } : { duration: 1.1 });

// ---------- controls ----------
const dateInput = $("date");
dateInput.min = "1950-02-01"; dateInput.max = addDays(today(), 9); dateInput.value = today();
// a typed or linked date outside the range never reaches the weather service
const inRange = d => !!d && d >= dateInput.min && d <= dateInput.max;
const RANGE_MSG = "Pilih tanggal dari 1 Feb 1950 sampai sembilan hari ke depan.";
const datePlan = () => inRange(dateInput.value) ? plan(dateInput.value, today()) : null;
const hint = () => {
  const p = datePlan();
  $("source-hint").textContent = !p ? RANGE_MSG : p.source === "era5" ? "Cuaca untuk tanggal ini berasal dari reanalisis ERA5." : "Cuaca untuk tanggal ini berasal dari prakiraan dan analisis ECMWF IFS.";
};
// Chromium fires "change" for every typed digit of the year (0002, 0020, 0201, 2019), so wait for the typing to stop
let dateTimer = null;
dateInput.addEventListener("change", () => {
  clearTimeout(dateTimer);
  dateTimer = setTimeout(() => { setChip(null); hint(); if (selected) run(); }, 500);
});
$("today").addEventListener("click", () => { clearTimeout(dateTimer); setChip(null); dateInput.value = today(); hint(); if (selected) run(); });
hint();

let searchTimer = null, searchId = 0, pickFirst = false;
const list = $("results"), qIn = $("q");
const searchNote = t => { list.replaceChildren(el("li", t, "sub")); list.hidden = false; };
const options = () => [...list.querySelectorAll("button")];
async function search(q) {
  const id = ++searchId;
  searchNote("Mencari…");
  try {
    const r = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(q)}&count=8&language=id&countryCode=ID`)
      .then(r => { track(r, false); if (!r.ok) throw new Error(r.status); return r.json(); });
    if (id !== searchId) return;
    list.replaceChildren();
    (r.results || []).forEach(x => {
      const b = el("button", [x.name, x.admin2, x.admin1].filter(Boolean).join(", ")); b.type = "button";
      b.addEventListener("click", () => { list.hidden = true; qIn.value = x.name; qIn.focus(); setChip(null); flyTo(x.latitude, x.longitude); choose(x.latitude, x.longitude, true); });
      const li = el("li"); li.append(b); list.append(li);
    });
    if (!list.children.length) { searchNote("Tidak ada tempat di Indonesia dengan nama itu. Coba ejaan lain, pilih banjir di bawah, atau klik langsung di peta."); announce(list.textContent); }
    else if (pickFirst) options()[0].click();
    else announce(`${list.children.length} tempat ditemukan. Tekan panah bawah untuk memilih.`);
  } catch { if (id === searchId) { searchNote("Pencarian tempat sedang tidak tersedia. Pilih banjir di bawah, atau klik langsung di peta untuk memilih tempat."); announce(list.textContent); } }
  pickFirst = false;
}
qIn.addEventListener("input", e => {
  clearTimeout(searchTimer); searchTimer = null; pickFirst = false;
  const q = e.target.value.trim();
  if (q.length < 3) { searchId++; list.hidden = true; return; }
  searchTimer = setTimeout(() => { searchTimer = null; search(q); }, 300);
});
// Enter takes the first place, searching at once if the list is not ready; the arrow keys walk the list
qIn.addEventListener("keydown", e => {
  if (e.key === "Enter") {
    e.preventDefault();
    const q = qIn.value.trim();
    if (q.length < 3) return;
    if (searchTimer === null && !list.hidden && options().length) options()[0].click();
    else { clearTimeout(searchTimer); searchTimer = null; pickFirst = true; search(q); }
  } else if (e.key === "ArrowDown" && !list.hidden && options().length) { e.preventDefault(); options()[0].focus(); }
});
list.addEventListener("keydown", e => {
  const o = options(), i = o.indexOf(document.activeElement);
  if (i < 0) return;
  if (e.key === "ArrowDown") { e.preventDefault(); o[Math.min(i + 1, o.length - 1)].focus(); }
  if (e.key === "ArrowUp") { e.preventDefault(); (i ? o[i - 1] : qIn).focus(); }
});
// Escape, a click anywhere else, or Tab out of the search closes the list. A press on a result keeps focus in the box
// (Safari does not focus buttons on click), so the list is still there when the click lands.
list.addEventListener("mousedown", e => e.preventDefault());
$("search").addEventListener("focusout", e => { if (!$("search").contains(e.relatedTarget)) list.hidden = true; });
$("search").addEventListener("keydown", e => { if (e.key === "Escape" && !list.hidden) { list.hidden = true; $("q").focus(); } });
document.addEventListener("click", e => { if (!$("search").contains(e.target)) list.hidden = true; });

// well-known floods: one click sets the place and the date (the site scores that one date, the notebook the best of ±3 days)
const chips = [...site.known_floods].sort((a, c) => c.date.localeCompare(a.date)).map(k => {
  const c = el("button", k.nama, "chip"); c.type = "button"; c.setAttribute("aria-pressed", "false");
  c.title = `${k.nama}, ${dateTxt(k.date)}`;
  c.addEventListener("click", () => { setChip(c); qIn.value = ""; list.hidden = true; clearTimeout(dateTimer); dateInput.value = k.date; hint(); flyTo(k.lat, k.lon); choose(k.lat, k.lon, true); });
  $("chips").append(c);
  return c;
});
const rove = k => chips.forEach((c, i) => (c.tabIndex = i === k ? 0 : -1));
rove(0);
$("chips").addEventListener("keydown", e => {
  const i = chips.indexOf(document.activeElement);
  const j = i < 0 ? null : { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: chips.length - 1 }[e.key];
  if (j == null) return;
  e.preventDefault();
  const k = (j + chips.length) % chips.length;
  rove(k); chips[k].focus(); chips[k].scrollIntoView({ block: "nearest", inline: "nearest" });
});
function setChip(active) { chips.forEach(c => c.setAttribute("aria-pressed", String(c === active))); if (active) rove(chips.indexOf(active)); }

// ---------- Open-Meteo quota ----------
// Every Open-Meteo response carries X-RateLimit-* headers: what the request cost, and the limit and remainder of the
// current 60-second window for this connection (others on the same network count too). The free limits per hour and per
// day (5.000 and 10.000, from Open-Meteo's pricing page) are not reported, so the site keeps this browser's own costs.
const quota = { limit: null, remaining: null };
let lookupCost = 0;                                          // what the latest lookup has cost so far
const USAGE = "om-usage", DAY = 864e5;
const usage = () => { try { return JSON.parse(localStorage.getItem(USAGE) || "[]").filter(([t]) => Date.now() - t < DAY); } catch { return []; } };
function track(r, lookup = true) {
  const h = k => parseFloat(r.headers.get(`x-ratelimit-${k}`)), cost = h("cost"), rem = h("remaining"), lim = h("limit");
  if (Number.isFinite(cost)) {
    if (lookup) lookupCost += cost;
    try { localStorage.setItem(USAGE, JSON.stringify([...usage(), [Date.now(), cost]])); } catch { /* the meter still shows the minute */ }
  }
  if (Number.isFinite(rem) && Number.isFinite(lim)) { quota.remaining = Math.max(0, rem); quota.limit = lim; }
  showQuota();
}
function showQuota() {
  if (quota.limit == null) return;
  const u = usage(), sum = a => a.reduce((s, [, c]) => s + c, 0), hour = sum(u.filter(([t]) => Date.now() - t < 36e5)), day = sum(u);
  const share = quota.remaining / quota.limit, low = share < 0.2, rem = nf.format(quota.remaining), lim = nf.format(quota.limit);
  $("quota").hidden = false; $("quota").classList.toggle("low", low);
  $("quota-bar").style.width = `${Math.min(1, share) * 100}%`;
  $("quota-text").textContent = low ? `Kuota cuaca hampir habis, sisa ${rem} dari ${lim}` : `Kuota cuaca ${rem} dari ${lim} per menit`;
  $("quota-full").textContent = `Koneksi Anda masih punya ${rem} dari ${lim} panggilan cuaca Open-Meteo untuk menit ini.`
    + (low ? " Kuotanya hampir habis, jadi tunggu sampai menit berikutnya sebelum mencari lagi." : "");
  $("quota-note").textContent = (lookupCost ? `Hasil terakhir memakai ${nf.format(lookupCost)} panggilan. ` : "")
    + `Peramban ini memakai ${nf.format(hour)} panggilan dalam satu jam terakhir dan ${nf.format(day)} dalam 24 jam terakhir. `
    + "Batas gratis Open-Meteo adalah 600 panggilan per menit, 5.000 per jam, dan 10.000 per hari. Sisa per menit sudah termasuk pemakaian orang lain di koneksi yang sama. Angka per jam dan per hari hanya dihitung dari peramban ini.";
}

// the notch opens its detail above itself; Escape or a click elsewhere closes it
const qBtn = $("quota-btn"), qPanel = $("quota-panel");
const openQuota = on => { qPanel.hidden = !on; qBtn.setAttribute("aria-expanded", String(on)); };
qBtn.addEventListener("click", () => openQuota(qPanel.hidden));
document.addEventListener("keydown", e => { if (e.key === "Escape" && !qPanel.hidden) { openQuota(false); qBtn.focus(); } });
document.addEventListener("click", e => { if (!$("quota").contains(e.target)) openQuota(false); });

// ---------- weather requests ----------
// Errors meant for the reader carry `user`; anything else is a fault of ours and gets a general sentence.
class Quota extends Error {}
const userError = msg => Object.assign(new Error(msg), { user: true });
const memo = new Map();                                     // answers already fetched this session cost nothing again
async function getJSON(url) {
  if (memo.has(url)) return memo.get(url);
  let r;
  try { r = await fetch(url, { signal: AbortSignal.timeout?.(20000) }); }
  catch (e) { throw userError(e?.name === "TimeoutError" ? "Layanan cuaca tidak menjawab dalam 20 detik. Coba lagi sebentar lagi." : "Layanan cuaca tidak dapat dihubungi. Periksa koneksi internet, lalu coba lagi."); }
  track(r);
  if (r.status === 429) {
    const wait = parseInt(r.headers.get("retry-after"), 10);
    throw Object.assign(new Quota(`Batas pemakaian gratis Open-Meteo untuk koneksi Anda sudah tercapai. ${Number.isFinite(wait) && wait > 0 ? `Coba lagi dalam ${nf.format(wait)} detik.` : "Coba lagi sebentar lagi."}`),
      { user: true, wait: Number.isFinite(wait) ? wait : 0 });
  }
  if (!r.ok) throw userError(`Layanan cuaca sedang bermasalah (kode ${r.status}). Coba lagi sebentar lagi.`);
  const json = await r.json();
  memo.set(url, json);
  return json;
}

function result(b, rain7, rain30, soil) {
  const pct = percentile(b, site.record_quantiles, model(features(b, rain7, rain30, soil)));
  return { pct, level: levelOf(site.levels, pct), zone: zoneOf(pct) };
}
const scored = (b, day, x) => ({ day, x, ...result(b, x.rain7, x.rain30, x.soil) });

// ---------- prediction ----------
// While a new result loads, the panel keeps its height, so the page under it does not jump.
const holdPanel = () => { const P = $("panel"); if (P.querySelector(".figure") && !P.style.minHeight) P.style.minHeight = `${P.offsetHeight}px`; };
const releasePanel = () => ($("panel").style.minHeight = "");
// After a choice on a narrow screen the result can sit off screen: bring it into view.
const revealPanel = () => {
  const r = $("panel").getBoundingClientRect();
  if (r.top < 0 || r.top > innerHeight * 0.55) $("panel").scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
};
function choose(lat, lon, user = false) {
  runId++; localId++; lastLocalText = "";                    // a lookup still in flight for the old place must not land here
  if (marker) marker.remove();
  marker = L.marker([lat, lon], { icon: L.divIcon({ className: "", html: '<div class="spot"></div>', iconSize: [18, 18], iconAnchor: [9, 9] }), keyboard: false, interactive: false }).addTo(map);
  const hits = findBasins(geo, lon, lat);
  if (selected) geoLayer.resetStyle(layers.get(selected.id));
  holdPanel();
  selected = null; view = null; tlStatus("Garis waktu muncul setelah Anda memilih tempat dan tanggal.");
  const P = $("panel"); P.replaceChildren(); P.removeAttribute("aria-busy");
  const none = msg => { releasePanel(); history.replaceState(null, "", location.pathname); P.append(el("p", msg, "sub")); announce(msg); };
  if (!hits.length) return none("Titik itu berada di luar unit hidrologi Indonesia yang dipetakan. Coba pilih titik di daratan Indonesia.");
  // units nest (each includes everything upstream): take the smallest one that holds the point
  const ready = hits.filter(h => h.ok && B.has(h.id)).map(h => B.get(h.id)).sort((a, c) => a.stat[0] - c.stat[0]);
  if (!ready.length) return none("Unit ini belum tersedia karena riwayat cuacanya belum dihitung. Unit berwarna biru sudah bisa dipakai.");
  selected = ready[0]; point = { lat, lon };
  layers.get(selected.id)?.setStyle({ weight: 3, color: css("--ink") }).bringToFront();
  if (user) revealPanel();
  run();
}

// One request for up to 60 scored days ending at the date. The date itself must be scored from its own 30 days; if the
// long request fails for any reason but the quota, the single 30-day request still gives the result, without a timeline.
let view = null, range = TIMELINE, runId = 0;
async function run() {
  const b = selected, date = dateInput.value, p = datePlan(), id = ++runId;
  view = null; lookupCost = 0;                               // view = null also makes the old bars inert while this loads
  const P = $("panel"), hadFocus = P.contains(document.activeElement);
  holdPanel();
  const place = el("h3", cap(name(b)), "place"); place.tabIndex = -1;
  P.replaceChildren(place);
  if (hadFocus) place.focus({ preventScroll: true });       // a retry button that just vanished hands focus to the heading
  if (!p) { releasePanel(); P.append(el("p", RANGE_MSG, "error")); tlStatus(RANGE_MSG, true); announce(RANGE_MSG); return; }
  history.replaceState(null, "", `?lat=${point.lat.toFixed(3)}&lon=${point.lon.toFixed(3)}&date=${date}`);
  P.setAttribute("aria-busy", "true");
  const loading = el("div", null, "loading");
  loading.append(el("p", `Mengambil data cuaca untuk ${b.points.length} titik di unit ini…`, "sub"));
  ["60%", "100%", "85%"].forEach(w => { const i = el("i"); i.style.width = w; loading.append(i); });
  P.append(loading); tlLoading();
  let pts, note = "";
  try {
    const ps = planSeries(date, today(), TIMELINE), s = seriesFrom(await getJSON(requestUrl(b.points, ps)), ps), idx = scoredDays(s);
    if (idx.at(-1) !== s.days.length - 1) throw new Error("the date has a gap in its own 30 days");
    pts = idx.filter(i => s.days[i] >= dateInput.min).slice(-TIMELINE).map(i => scored(b, s.days[i], inputsAt(s, i)));
    if (!pts.length) throw new Error("no day to show");
  } catch (e) {
    try {
      if (e instanceof Quota || id !== runId) throw e;     // a superseded lookup spends nothing more
      pts = [scored(b, date, inputsFrom(await getJSON(requestUrl(b.points, p)), p))];
      note = "Garis waktu tidak tersedia untuk tanggal ini karena data cuaca hari-hari sebelumnya tidak lengkap. Hasil di atas tetap dihitung dari cuaca 30 hari yang berakhir pada tanggal itu.";
    } catch (e2) {
      if (id === runId) fail(e2);
      return;
    }
  }
  if (id !== runId) return;
  P.removeAttribute("aria-busy");
  view = { b, source: p.source, pts, sel: pts.length - 1, note };
  showDay(view.sel);
}

// A failed lookup says why in Indonesian and offers a retry; after a 429 the retry waits out Retry-After.
function fail(e) {
  const P = $("panel"), msg = e.user ? e.message
    : "Data cuaca untuk tanggal ini belum lengkap atau tidak dapat dibaca, jadi hasilnya belum bisa dihitung. Coba tanggal lain, atau coba lagi.";
  if (!e.user) console.warn(e);
  P.querySelector(".loading")?.remove(); P.removeAttribute("aria-busy"); releasePanel();
  const retry = el("button", "Coba lagi", "btn"); retry.type = "button";
  retry.addEventListener("click", () => { if (selected && !retry.disabled) run(); });
  P.append(el("p", msg, "error"), retry);
  if (e.wait > 0) {
    let left = e.wait; retry.disabled = true;
    const tick = () => {
      if (!retry.isConnected) return;
      if (left <= 0) { retry.disabled = false; retry.textContent = "Coba lagi"; return; }
      retry.textContent = `Bisa dicoba lagi dalam ${nf.format(left--)} detik`; setTimeout(tick, 1000);
    };
    tick();
  }
  tlStatus("Garis waktu menunggu hasil di atas.");
  announce(msg);
}

// Show day k of the timeline: the result panel, the bars and the local rain all follow it.
function showDay(k) {
  const v = view, d = v.pts[k];
  v.sel = k;
  dateInput.value = d.day; hint();
  history.replaceState(null, "", `?lat=${point.lat.toFixed(3)}&lon=${point.lon.toFixed(3)}&date=${d.day}`);
  const p = { source: v.source, start: addDays(d.day, -29), end: d.day };
  // a saved result is one unit, one day and one 28 km cell (the local rain belongs to the point)
  const key = `${v.b.id}|${d.day}|${cellKey(point.lat, point.lon)}`;
  localRain(v.b, p, render(v.b, p, d, key), key);
  drawTimeline();
  announce(`${cap(name(v.b))}, ${dateTxt(d.day)}. Peringkat ${rankTxt(d.pct)}, tingkat ${LV_NAME[d.level]}.`);
}
// A day of another source would give a different number on a fresh load of its link, so it is fetched afresh.
function stepTo(k) {
  const d = view.pts[k];
  if (plan(d.day, today())?.source !== view.source) { dateInput.value = d.day; hint(); run(); return; }
  lookupCost = 0;                                            // a day inside the timeline costs only its local rain
  showDay(k);
}
const firstShown = () => Math.max(0, view.pts.length - range);
function shiftDate(days) {
  const day = addDays(view.pts[view.sel].day, days);
  if (day < dateInput.min || day > dateInput.max) return;
  dateInput.value = day; hint(); run();
}
$("tl-prev").addEventListener("click", () => { if (!view) return; view.sel > firstShown() ? stepTo(view.sel - 1) : shiftDate(-1); });
$("tl-next").addEventListener("click", () => { if (!view) return; view.sel < view.pts.length - 1 ? stepTo(view.sel + 1) : shiftDate(1); });
[["tl-30", 30], ["tl-60", 60]].forEach(([id, n]) => $(id).addEventListener("click", () => {
  if (!view) return;
  range = n;
  if (view.sel < firstShown()) showDay(view.pts.length - 1); else drawTimeline();
}));

// Rain on the 0.25-degree cell at the chosen point, next to the unit's level. It never blocks or replaces that level.
let localId = 0, lastLocalText = "";
async function localRain(b, p, { slot, level }, key) {
  const lid = ++localId, k = cellKey(point.lat, point.lon);
  const clear = () => { if (lid === localId) { slot.textContent = ""; slot.classList.remove("stale"); lastLocalText = ""; } };
  if (!cells.cells[k]) return clear();                     // sea, or a cell with no record
  // Quick clicks step through many days: only the day the selection rests on is fetched (about 9 calls each), and the
  // dimmed text of the previous day covers the wait. Days already fetched answer at once.
  const url = localUrl(cellPoints(point.lat, point.lon), p);
  if (!memo.has(url)) { await new Promise(r => setTimeout(r, 250)); if (lid !== localId) return; }
  try {
    const mm = rain7From(await getJSON(url)), share = rainShare(cells, k, mm);
    if (lid !== localId) return;
    slot.classList.remove("stale");
    slot.textContent = `Di sekitar titik yang dipilih, dalam sel grid 28 km, hujan selama 7 hari terakhir mencapai ${nf.format(mm)} mm. Itu lebih tinggi daripada ${share >= 1 ? "hari mana pun" : persen(share) + " hari"} dalam catatan sel ini dari ${span(cells.record_years)}.`
      + (share >= 0.95 && (level === "Typical" || level === "Elevated")
        ? ` Hujan di titik ini jauh di atas normal, meski rata-rata unitnya tidak. Unit ini luas, ${nf.format(areaOf(b))} km², sehingga banjir lokal tetap mungkin terjadi.` : "");
    lastLocalText = slot.textContent;
    const text = `${nf.format(mm)} mm, di atas ${share >= 1 ? "semua" : pctTxt(share)} hari`;
    saved.filter(s => s.key === key && !s.local).forEach(s => (s.local = text));
    lastLocal = { key, text };
    renderCompare();
  } catch { clear(); /* the unit's result stands on its own */ }
}

// display position on the gauge and the timeline: the top bands are stretched so 99–100% stays visible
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
  ZONES.forEach(z => { const s = el("span"); s.style.width = `${100 * (gaugePos(z.hi) - gaugePos(z.lo))}%`; paintZone(s, z); track.append(s); });
  rail.append(el("span", null, "pin"));
  // no "100" tick: it sits too close to "99" on a phone, and the end of the track says it
  STOPS.slice(0, -1).forEach(([v, pos]) => { const t = el("span", String(Math.round(v * 100))); t.style.left = `${pos * 100}%`; ticks.append(t); });
  inner.append(track, rail); box.append(inner, ticks);
  return { box, set: p => (rail.style.transform = `translateX(${gaugePos(p) * 100}%)`) };
}

function render(b, p, d, key) {
  const x = d.x, P = $("panel");
  const place = el("h3", cap(name(b)), "place"); place.tabIndex = -1;
  const head = el("div"); head.append(place, el("div", `${dateTxt(p.end)}. Unit hidrologi seluas ${nf.format(areaOf(b))} km².`, "sub"));
  const badge = el("div", null, "badge"), lvt = el("span"), mine = el("span", null, "mine");
  badge.append(lvt, mine);
  const fig = el("div", null, "figure"), num = el("span");
  fig.append(num, el("small", "dari semua hari"));
  const g = gauge(), sentence = el("p"), mean = el("p", null, "meaning"), reach = el("p", null, "note"), slot = el("p", null, "local");
  const yrs = span(b.record_years || "1999-2026");
  // the previous day's local rain stays, dimmed, until this day's arrives, so the panel does not jump
  if (cells.cells[cellKey(point.lat, point.lon)]) { slot.textContent = lastLocalText || "Memuat hujan di sekitar titik ini…"; slot.classList.add("stale"); }

  const show = (rain7, rain30, soil, scenario) => {
    const { pct, level, zone: z } = result(b, rain7, rain30, soil);
    lvt.textContent = LV_NAME[level] + (z.tag ? `, ${z.tag}` : "");
    mine.textContent = scenario ? "skenario Anda" : "";
    mine.hidden = !scenario;
    paintZone(badge, z);
    num.textContent = rankTxt(pct);
    g.set(pct);
    layers.get(b.id)?.setStyle({ fillColor: css(z.color), color: css("--ink"), fillOpacity: 0.55, weight: 3 });
    sentence.textContent = pct >= 1 ? `Kondisi hari itu lebih rawan banjir daripada semua hari yang tercatat di unit ini dari ${yrs}.`
      : `Kondisi hari itu lebih rawan banjir daripada ${rankPersen(pct)} hari yang tercatat di unit ini dari ${yrs}.`;
    mean.replaceChildren(el("strong", "Artinya,"), ` ${meaning(z)[0].toLowerCase()}${meaning(z).slice(1)}`);
    reach.textContent = level === "Typical"
      ? `Tingkat Biasa tidak berarti aman. Sebanyak ${persen(site.typical_share)} hari banjir yang terpetakan satelit justru terjadi pada hari bertingkat Biasa.`
      : `Dalam pengujian di Indonesia, ${persen(site.reach[level])} hari banjir yang terpetakan satelit mencapai tingkat ${LV_NAME[level]}${level === "Very high" ? "" : " atau lebih"}.`;
    return { pct, level };
  };

  const facts = el("dl", null, "facts");
  const fact = (k, v, extra) => { const dd = el("dd", v); if (extra) dd.append(el("span", ` ${extra}`)); facts.append(el("dt", k), dd); };
  fact("Hujan 7 hari terakhir", `${nf.format(x.rain7)} mm`, `(median unit ${nf.format(b.r7_med)} mm)`);
  fact("Hujan 30 hari terakhir", `${nf.format(x.rain30)} mm`, `(median unit ${nf.format(b.r30_med)} mm)`);
  fact("Kelembapan tanah lapisan atas", `${nf.format(wetnessPct(b, x.soil))}% dari rentang unit`);
  fact("Luas unit", `${nf.format(areaOf(b))} km²`);
  fact("Sumber cuaca", `${p.source === "era5" ? "Reanalisis ERA5" : "ECMWF IFS"} dari ${b.points.length} titik`);
  fact("Periode cuaca", `${dateTxt(p.start)} sampai ${dateTxt(p.end)}`);

  // save the real result (never a scenario) for the comparison table
  // a saved result stays focusable: the button says "Sudah disimpan" and ignores clicks instead of disabling itself
  const save = el("button", null, "btn primary");
  save.type = "button";
  const markSaved = () => { const on = saved.some(s => s.key === key); save.textContent = on ? "Sudah disimpan" : "Simpan untuk dibandingkan"; save.setAttribute("aria-disabled", String(on)); };
  save.addEventListener("click", () => {
    if (save.getAttribute("aria-disabled") === "true") return;
    saved.push({ key, place: name(b), day: p.end, pct: d.pct, level: d.level, zone: d.zone, area: areaOf(b), local: lastLocal?.key === key ? lastLocal.text : null });
    if (saved.length > 8) saved.shift();
    renderCompare(); markSaved();
  });
  markSaved();
  refreshSave = markSaved;
  const actions = el("div", null, "actions"); actions.append(save);

  const play = el("details", null, "play"), body = el("div", null, "play-body"), reset = el("button", "Kembali ke data asli", "btn"), summary = el("summary", "Ubah skenario hujan dan tanah");
  play.append(summary, body);
  reset.type = "button"; reset.hidden = true;
  body.append(el("p", "Geser untuk melihat bagaimana hujan atau tanah yang lebih basah mengubah tingkatnya. Hasil yang disimpan tetap memakai data asli.", "note"));
  const start = [x.rain7, x.rain30, wetnessPct(b, x.soil)];
  const sliders = [["Hujan 7 hari terakhir", " mm", Math.max(b.r7_max, x.rain7)], ["Hujan 30 hari terakhir", " mm", Math.max(b.r30_max, x.rain30)], ["Kelembapan tanah lapisan atas", "%", 100]]
    .map(([label, unit, max], i) => {
      const box = el("div", null, "slider"), top = el("div", null, "top"), out = el("span", null, "out"), s = el("input"), lab = el("label", label);
      s.type = "range"; s.min = 0; s.max = String(Math.ceil(max)); s.step = 1; s.value = String(Math.round(start[i]));
      s.id = "s" + i; lab.htmlFor = s.id; out.setAttribute("aria-hidden", "true");
      top.append(lab, out); box.append(top, s); body.append(box);
      return { s, out, unit };
    });
  body.append(reset);
  const label = () => sliders.forEach(({ s, out, unit }) => { out.textContent = `${s.value}${unit}`; s.setAttribute("aria-valuetext", `${s.value}${unit}`); });
  let said = null;
  sliders.forEach(({ s }, i) => s.addEventListener("input", () => {
    // 30-day rain always holds the 7-day rain, so the two sliders push each other
    if (i === 0 && +s.value > +sliders[1].s.value) sliders[1].s.value = s.value;
    if (i === 1 && +s.value < +sliders[0].s.value) sliders[0].s.value = s.value;
    label();
    const r7 = +sliders[0].s.value, r30 = Math.max(+sliders[1].s.value, r7), w = +sliders[2].s.value / 100;
    const r = show(r7, r30, b.s_lo + w * (b.s_hi - b.s_lo), true);
    reset.hidden = false;
    clearTimeout(said);                                    // one announcement once the slider rests, never one per step
    said = setTimeout(() => announce(`Skenario Anda, peringkat ${rankTxt(r.pct)}, tingkat ${LV_NAME[r.level]}.`), 600);
  }));
  reset.addEventListener("click", () => {
    clearTimeout(said);
    sliders.forEach(({ s }, i) => (s.value = String(Math.round(start[i]))));
    label(); show(x.rain7, x.rain30, x.soil, false); reset.hidden = true;
    summary.focus();
    announce(`Kembali ke data asli, peringkat ${rankTxt(d.pct)}, tingkat ${LV_NAME[d.level]}.`);
  });
  label();

  const hadFocus = P.contains(document.activeElement);
  P.replaceChildren(head, badge, fig, sentence, g.box, mean, reach, slot, facts, actions, play);
  if (hadFocus) place.focus({ preventScroll: true });
  releasePanel();
  const { level } = show(x.rain7, x.rain30, x.soil, false);
  return { slot, level };
}

// ---------- timeline ----------
const tlButtons = ["tl-prev", "tl-next", "tl-30", "tl-60"];
function tlStatus(text, isError) {
  tlButtons.forEach(id => ($(id).disabled = true));
  $("tl-sub").textContent = "Pilih tempat untuk melihat peringkat hariannya.";
  $("tl-note").textContent = "";
  const body = $("tl-body"); body.classList.remove("busy"); body.removeAttribute("aria-busy");
  body.replaceChildren(el("p", text, `tl-status ${isError ? "error" : "sub"}`));
}
// A re-run for the same place keeps the old bars, dimmed and inert, and leaves the buttons where they are, so the
// page does not jump and the focused button keeps its focus; a first run shows a loading line.
function tlLoading() {
  const body = $("tl-body");
  if (body.querySelector(".tl-bars")) { body.classList.add("busy"); body.setAttribute("aria-busy", "true"); }
  else tlStatus("Memuat garis waktu…");
  $("tl-sub").textContent = `Memuat peringkat harian ${name(selected)}…`;
}
// disabling the focused button would drop focus to the page, so focus moves to its partner first
const setDisabled = (id, on) => {
  const btn = $(id), other = $(id === "tl-next" ? "tl-prev" : "tl-next");
  if (on && document.activeElement === btn && !other.disabled) other.focus();
  btn.disabled = on;
};
function drawTimeline() {
  const v = view, start = firstShown(), shown = v.pts.slice(start), sel = v.pts[v.sel], H = 220, n = shown.length;
  $("tl-body").classList.remove("busy"); $("tl-body").removeAttribute("aria-busy");
  setDisabled("tl-prev", v.sel === start && addDays(sel.day, -1) < dateInput.min);
  setDisabled("tl-next", v.sel === v.pts.length - 1 && addDays(sel.day, 1) > dateInput.max);
  $("tl-30").disabled = $("tl-60").disabled = v.pts.length <= 30;
  $("tl-30").setAttribute("aria-pressed", String(range === 30)); $("tl-60").setAttribute("aria-pressed", String(range === 60));
  $("tl-sub").textContent = `Peringkat harian unit ini dari ${dateTxt(shown[0].day)} sampai ${dateTxt(shown[n - 1].day)}. Hari yang dipilih, ${dateTxt(sel.day)}, berperingkat ${rankPersen(sel.pct)}, tingkat ${LV_NAME[sel.level]}.`;

  const tl = el("div", null, "tl"), y = el("div", null, "tl-y"), scroll = el("div", null, "tl-scroll"), plot = el("div", null, "tl-plot");
  y.setAttribute("aria-hidden", "true");
  [[0, "0%"], [0.7, "70"], [0.8, "80"], [0.95, "95"], [0.99, "99"], [1, "100"]].forEach(([p, t]) => { const s = el("span", t); s.style.bottom = `${gaugePos(p) * H}px`; y.append(s); });
  const top = shown.reduce((m, d) => (d.pct > m.pct ? d : m), shown[0]), low = shown.reduce((m, d) => (d.pct < m.pct ? d : m), shown[0]);
  plot.setAttribute("role", "img");
  plot.setAttribute("aria-label", `Peringkat harian ${name(v.b)} dari ${dateTxt(shown[0].day)} sampai ${dateTxt(shown[n - 1].day)}. Terendah ${rankTxt(low.pct)} pada ${dateTxt(low.day)}, tertinggi ${rankTxt(top.pct)} pada ${dateTxt(top.day)}. Pada tanggal yang dipilih, ${dateTxt(sel.day)}, peringkatnya ${rankTxt(sel.pct)} dengan tingkat ${LV_NAME[sel.level]}.`);

  const bars = el("div", null, "tl-bars");
  [0.8, 0.95, 0.99].forEach(t => { const l = el("div", null, "tl-line"); l.style.bottom = `${gaugePos(t) * H}px`; bars.append(l); });
  shown.forEach((d, j) => {
    const s = el("span"); s.dataset.k = String(start + j);
    s.style.height = `${Math.max(3, gaugePos(d.pct) * H)}px`;
    paintZone(s, d.zone);
    if (start + j === v.sel) s.classList.add("sel");
    s.title = `${dateTxt(d.day)}, ${rankTxt(d.pct)}, ${LV_NAME[d.level]}`;
    bars.append(s);
  });
  bars.addEventListener("click", e => { const k = e.target.dataset?.k; if (view && k != null) stepTo(+k); });

  // date labels: the selected day always, then the ends and the middle where they do not crowd it
  const xs = el("div", null, "tl-x"), selJ = v.sel - start, marks = [selJ];
  [0, n - 1, Math.round((n - 1) / 2)].forEach(j => { if (marks.every(o => Math.abs(o - j) > n * 0.2)) marks.push(j); });
  marks.forEach(j => {
    const s = el("span", dateTxt(shown[j].day), j === selJ ? "sel" : null);
    if (j === 0) { s.classList.add("first"); s.style.left = "0"; }
    else if (j === n - 1) { s.classList.add("last"); s.style.left = "100%"; }
    else s.style.left = `${(j + 0.5) / n * 100}%`;
    xs.append(s);
  });
  xs.setAttribute("aria-hidden", "true");

  const rains = shown.map(d => d.x.rain[d.x.rain.length - 1]), peak = Math.max(...rains), peakDay = shown[rains.indexOf(peak)].day;
  const rain = el("div", null, "tl-rain");
  rain.setAttribute("aria-hidden", "true");
  rains.forEach(r => { const s = el("span"); s.style.height = `${Math.max(1, 70 * r / Math.max(peak, 10))}px`; rain.append(s); });
  plot.append(bars, xs, rain);
  scroll.append(plot); tl.append(y, scroll);
  $("tl-body").replaceChildren(tl, el("p", `Batang biru di bagian bawah adalah hujan harian rata-rata seluruh unit. Puncaknya ${nf.format(peak)} mm pada ${dateTxt(peakDay)}.`, "tl-rain-label"));
  // on a narrow screen the plot scrolls: start with the selected day in view, not the oldest one
  const selEl = bars.querySelector(".sel");
  if (selEl) scroll.scrollLeft = Math.max(0, selEl.offsetLeft + selEl.offsetWidth / 2 - scroll.clientWidth / 2);
  scrollable(scroll, "Batang garis waktu, bisa digeser ke samping");

  // IFS days more than five days old reopen from ERA5 (the source their own link would use), so they can differ a little
  const switchDay = addDays(today(), -6), older = v.source === "ifs" && shown.some(d => d.day <= switchDay);
  const short = v.source === "ifs" && !v.note
    ? ` Untuk tanggal terbaru, cuaca berasal dari prakiraan ECMWF IFS, yang hanya menyimpan beberapa minggu data ke belakang, jadi garis waktunya ${v.pts.length} hari.`
      + (older ? ` Batang sampai ${dateTxt(switchDay)} juga memakai prakiraan itu. Bila diklik, hari itu dihitung ulang dengan reanalisis ERA5, jadi angkanya bisa sedikit berbeda.` : "") : "";
  $("tl-note").textContent = v.note || `Setiap batang adalah satu hari, dinilai dengan cara yang sama seperti hasil di atas, dari cuaca 30 hari yang berakhir pada hari itu. Garis titik-titik menandai batas 80, 95 dan 99 persen. Klik sebuah batang, atau pakai tombol Hari sebelumnya dan Hari berikutnya, untuk membuka hasil hari itu.${short} Diolah dari data cuaca Open-Meteo.`;
}

// ---------- comparison ----------
const saved = [];
let lastLocal = null, refreshSave = null;
function renderCompare() {
  $("h-banding").textContent = saved.length ? `Perbandingan (${saved.length})` : "Perbandingan";
  $("banding-sub").textContent = saved.length ? "Hasil yang Anda simpan tetap ada selama halaman ini terbuka."
    : "Belum ada hasil yang disimpan. Tekan \"Simpan untuk dibandingkan\" pada sebuah hasil untuk menaruhnya di sini, selama halaman ini terbuka.";
  if (!saved.length) return $("banding-tbl").replaceChildren();
  const table = el("table"), head = el("tr"), body = el("tbody");
  [["Tempat dan tanggal"], ["Tingkat"], ["Peringkat unit", "num"], ["Hujan lokal 7 hari", "num"], ["Luas unit", "num"], ["Hapus"]]
    .forEach(([t, c]) => { const th = el("th", t, c); th.scope = "col"; head.append(th); });
  const thead = el("thead"); thead.append(head);
  saved.forEach((s, i) => {
    const tr = el("tr"), lvl = el("span", LV_NAME[s.level], "lvl"), cell = el("td"), del = el("button", "Hapus", "btn");
    paintZone(lvl, s.zone); cell.append(lvl);
    del.type = "button"; del.setAttribute("aria-label", `Hapus ${s.place}, ${dateTxt(s.day)}`);
    del.addEventListener("click", () => {
      saved.splice(i, 1); renderCompare(); refreshSave?.();
      const left = [...$("banding-tbl").querySelectorAll("tbody button")];
      (left[Math.min(i, left.length - 1)] || $("h-banding")).focus();
    });
    const delCell = el("td"); delCell.append(del);
    tr.append(el("td", `${s.place}, ${dateTxt(s.day)}`), cell, el("td", rankTxt(s.pct), "num pct"), el("td", s.local || "-", "num"), el("td", `${nf.format(s.area)} km²`, "num"), delCell);
    body.append(tr);
  });
  table.append(thead, body);
  $("banding-tbl").replaceChildren(table);
  scrollable($("banding-tbl"), "Tabel perbandingan, bisa digeser ke samping");
}

// ---------- start: link parameters, or an inviting empty state ----------
const qs = new URLSearchParams(location.search);
if (qs.get("date")) { dateInput.value = qs.get("date"); hint(); }
const qlat = parseFloat(qs.get("lat")), qlon = parseFloat(qs.get("lon"));
if (qlat > -12 && qlat < 7 && qlon > 94 && qlon < 142) { map.setView([qlat, qlon], 7.5); choose(qlat, qlon); }
else {
  const box = el("div", null, "empty"), steps = el("ol", null, "steps");
  [["1", "Pilih tempat", "Klik unit berwarna biru di peta, cari nama tempat, atau pilih salah satu banjir besar di atas."],
   ["2", "Pilih tanggal", "Tanggalnya bisa dari 1950 sampai sembilan hari ke depan."],
   ["3", "Baca dan bandingkan", "Lihat persentase dan artinya, telusuri garis waktunya, lalu simpan hasil untuk dibandingkan."]].forEach(([n, t, d]) => {
    const li = el("li"), txt = el("div"); txt.append(el("strong", t), el("div", d, "sub")); li.append(el("b", n), txt); steps.append(li);
  });
  box.append(el("div", "Mulai di sini", "place"), steps);
  $("panel").replaceChildren(box);
}
