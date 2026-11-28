// Flood What-If, live: weather from Open-Meteo -> the model's three inputs -> score -> rank against the basin's record.
// No DOM access here, so Node can test it against the Python pipeline (test/whatif.test.mjs).

const DAY = 86400000;
const t0 = s => Date.parse(s + "T00:00:00Z");
export const addDays = (s, n) => new Date(t0(s) + n * DAY).toISOString().slice(0, 10);
export const daysBetween = (a, b) => Math.round((t0(b) - t0(a)) / DAY);
export const WINDOW = 30;

// ERA5 reaches the archive about 5 days late, so older dates use it; the recent past and up to 9 days
// ahead use ECMWF's IFS model. One source per 30-day window, never mixed.
export function plan(date, today) {
  const start = addDays(date, -(WINDOW - 1));
  if (daysBetween(date, today) >= 6) return { source: "era5", start, end: date };
  if (daysBetween(today, date) <= 9) return { source: "ifs", start, end: date };
  return null;
}

export function requestUrl(points, p) {
  const q = `latitude=${points.map(x => x[0]).join(",")}&longitude=${points.map(x => x[1]).join(",")}` +
    `&daily=precipitation_sum&hourly=soil_moisture_0_to_7cm&timezone=UTC&start_date=${p.start}&end_date=${p.end}`;
  return p.source === "era5"
    ? `https://archive-api.open-meteo.com/v1/archive?${q}&models=era5_seamless`
    : `https://api.open-meteo.com/v1/forecast?${q}&models=ecmwf_ifs`;
}

// The timeline: up to `days` scored days ending at the date, all from the date's own source. The IFS forecast endpoint
// refuses a start more than about 92 days back and has values for only some weeks of that, so its start is held at
// 90 days back; the days it has no values for come back empty and only shorten the timeline (seriesFrom, scoredDays).
export const IFS_BACK = 90;
export function planSeries(date, today, days) {
  const p = plan(date, today);
  if (!p) return null;
  let start = addDays(date, -(days + WINDOW - 2));
  if (p.source === "ifs" && daysBetween(start, today) > IFS_BACK) start = addDays(today, -IFS_BACK);
  return { ...p, start };
}

// Daily rain and topsoil moisture averaged over the sample points, for every day of the request. A day with any
// missing value stays null: a gap must never be read as zero rain.
export function seriesFrom(json, p) {
  const locs = Array.isArray(json) ? json : [json];
  const days = locs[0]?.daily?.time || [], n = daysBetween(p.start, p.end) + 1;
  if (days.length !== n || days[0] !== p.start || days[n - 1] !== p.end)
    throw new Error(`data cuaca seharusnya ${n} hari, ${p.start} sampai ${p.end}, tetapi yang diterima ${days.length} hari`);
  const rain = new Array(n).fill(0), soil = new Array(n).fill(0), noRain = new Array(n).fill(false), noSoil = new Array(n).fill(false);
  for (const L of locs) {
    const r = L.daily.precipitation_sum, h = L.hourly.soil_moisture_0_to_7cm;
    if (r.length !== n || h.length !== n * 24) throw new Error("data cuaca tidak lengkap");
    for (let d = 0; d < n; d++) {
      if (r[d] == null) noRain[d] = true; else rain[d] += r[d] / locs.length;
      let s = 0;
      for (let k = 0; k < 24; k++) { const v = h[d * 24 + k]; if (v == null) noSoil[d] = true; else s += v; }
      soil[d] += s / 24 / locs.length;
    }
  }
  return { days, rain: rain.map((v, d) => (noRain[d] ? null : v)), soil: soil.map((v, d) => (noSoil[d] ? null : v)) };
}

// The model's three inputs on day i of a series, from that day's own 30 days. Any gap in them is an error.
export function inputsAt(s, i) {
  if (i < WINDOW - 1) throw new Error(`hari ke-${i} tidak punya 30 hari data sebelumnya`);
  for (let d = i - WINDOW + 1; d <= i; d++) {
    if (s.rain[d] == null) throw new Error(`tidak ada nilai hujan untuk ${s.days[d]}`);
    if (s.soil[d] == null) throw new Error(`tidak ada nilai kelembapan tanah untuk ${s.days[d]}`);
  }
  const rain = s.rain.slice(i - WINDOW + 1, i + 1), sum = (a, b) => rain.slice(a, b).reduce((x, y) => x + y, 0);
  return { rain7: sum(WINDOW - 7, WINDOW), rain30: sum(0, WINDOW), soil: s.soil[i], rain, soilSeries: s.soil.slice(i - WINDOW + 1, i + 1), days: s.days.slice(i - WINDOW + 1, i + 1) };
}

// Indices of the days that can be scored: all of their 30 days have values. Leading gaps just shorten the list.
export function scoredDays(s) {
  const ok = s.days.map((_, d) => s.rain[d] != null && s.soil[d] != null), out = [];
  for (let i = WINDOW - 1, run = ok.slice(0, WINDOW).filter(Boolean).length; i < s.days.length; i++) {
    if (i >= WINDOW) run += (ok[i] ? 1 : 0) - (ok[i - WINDOW] ? 1 : 0);
    if (run === WINDOW) out.push(i);
  }
  return out;
}

// The single-date path: exactly one 30-day window, every value present.
export function inputsFrom(json, p) {
  const s = seriesFrom(json, p);
  if (s.days.length !== WINDOW) throw new Error(`data cuaca seharusnya ${WINDOW} hari, ${p.start} sampai ${p.end}, tetapi yang diterima ${s.days.length} hari`);
  return inputsAt(s, WINDOW - 1);
}

export function makeModel(M) {
  return x => {
    let s = M.baseline;
    for (const t of M.trees) {
      let n = 0;
      while (!t.leaf[n]) { const v = x[t.f[n]]; n = (Number.isNaN(v) ? t.m[n] : v <= t.t[n]) ? t.l[n] : t.r[n]; }
      s += t.v[n];
    }
    return 1 / (1 + Math.exp(-s));
  };
}

// Feature vector exactly as in training (soil_rel is not clipped there either).
export const features = (b, rain7, rain30, soil) =>
  [rain7, rain30, soil, rain7 / b.q7, rain30 / b.q30, (soil - b.s_lo) / (b.s_hi - b.s_lo)].concat(b.stat);

// Share of the basin's 1999-2026 days that scored at or below p, interpolated between stored quantiles.
export function percentile(b, quantiles, p) {
  const rec = b.record;
  if (p < rec[0]) return 0;
  let k = 0;
  while (k + 1 < rec.length && rec[k + 1] <= p) k++;
  let pct = quantiles[k];
  if (k + 1 < rec.length && rec[k + 1] > rec[k]) pct += (quantiles[k + 1] - quantiles[k]) * (p - rec[k]) / (rec[k + 1] - rec[k]);
  return pct;
}

export const levelOf = (levels, pct) => levels.find(([c]) => pct >= c)[1];

// One test's bands (basins.json "bands", from scripts/level_bands.py) summed over [lo, hi), which must be band edges:
// the share of flood days that fell there, and how many times more often than on an average day of the unit (1 = average).
export function zoneLift(test, lo, hi) {
  let share = 0;
  for (const b of test.bands) {
    const [a, c] = b.band.split("-").map(Number);
    if (a >= lo - 1e-9 && c <= hi + 1e-9) share += b.flood_share;
  }
  return { share, lift: share / (hi - lo) };
}
export const wetnessPct = (b, soil) => Math.min(Math.max((soil - b.s_lo) / (b.s_hi - b.s_lo), 0), 1) * 100;

// Point-in-polygon (ray casting) over GeoJSON Polygon / MultiPolygon features; holes respected.
function inRing(ring, x, y) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
const inPolygon = (rings, x, y) => inRing(rings[0], x, y) && !rings.slice(1).some(r => inRing(r, x, y));
const holds = (f, lon, lat) => (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).some(rings => inPolygon(rings, lon, lat));
export const findBasin = (geojson, lon, lat) => geojson.features.find(f => holds(f, lon, lat))?.properties ?? null;
// Every unit that holds the point: a unit includes everything upstream of it, so units on one river are nested.
export const findBasins = (geojson, lon, lat) => geojson.features.filter(f => holds(f, lon, lat)).map(f => f.properties);

// ---------- local rain: the 0.25-degree ERA5 cell at the chosen point (site/data/cells.json) ----------
export const cellKey = (lat, lon) => `${Math.round(lat * 4)},${Math.round(lon * 4)}`;

// Nine points across the cell, so the 9 km IFS grid is averaged over it; on ERA5 all nine fall in the same cell.
export function cellPoints(lat, lon) {
  const la = Math.round(lat * 4) / 4, lo = Math.round(lon * 4) / 4, d = [-0.083, 0, 0.083];
  return d.flatMap(a => d.map(b => [+(la + a).toFixed(3), +(lo + b).toFixed(3)]));
}

// Only the last 7 days of the unit's window are needed. cell_selection=nearest keeps Open-Meteo on the grid cell the
// stored quantiles were built from (its default may move a coastal point to a neighbouring land cell).
export function localUrl(points, p) {
  const q = `latitude=${points.map(x => x[0]).join(",")}&longitude=${points.map(x => x[1]).join(",")}` +
    `&daily=precipitation_sum&timezone=UTC&cell_selection=nearest&start_date=${addDays(p.end, -6)}&end_date=${p.end}`;
  return p.source === "era5"
    ? `https://archive-api.open-meteo.com/v1/archive?${q}&models=era5`
    : `https://api.open-meteo.com/v1/forecast?${q}&models=ecmwf_ifs`;
}

// Rain over the 7 days, averaged over the points. A gap is an error, never zero rain.
export function rain7From(json) {
  const locs = Array.isArray(json) ? json : [json];
  let sum = 0;
  for (const L of locs) {
    const r = L.daily?.precipitation_sum || [];
    if (r.length !== 7 || r.some(v => v == null)) throw new Error("data hujan lokal tidak lengkap");
    sum += r.reduce((x, y) => x + y, 0);
  }
  return sum / locs.length;
}

// Share of the cell's days with no more 7-day rain than this; null where the cell has no record (sea).
export function rainShare(cells, key, mm) {
  const q = cells.cells[key];
  return q ? percentile({ record: q }, cells.levels, mm * 10) : null;   // stored in 0.1 mm
}
