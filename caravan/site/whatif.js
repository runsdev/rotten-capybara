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

// Average the sample points, then build rain over the last 7 and 30 days and the day's topsoil moisture.
// Any missing value is an error: a gap must never be read as zero rain.
export function inputsFrom(json, p) {
  const locs = Array.isArray(json) ? json : [json];
  const days = locs[0]?.daily?.time || [];
  if (days.length !== WINDOW || days[0] !== p.start || days[WINDOW - 1] !== p.end)
    throw new Error(`expected ${WINDOW} days ${p.start} to ${p.end}, got ${days.length}`);
  const rain = new Array(WINDOW).fill(0), soil = new Array(WINDOW).fill(0), n = locs.length;
  for (const L of locs) {
    const r = L.daily.precipitation_sum, h = L.hourly.soil_moisture_0_to_7cm;
    if (r.length !== WINDOW || h.length !== WINDOW * 24) throw new Error("incomplete weather series");
    for (let d = 0; d < WINDOW; d++) {
      if (r[d] == null) throw new Error(`no rain value for ${days[d]}`);
      let s = 0;
      for (let k = 0; k < 24; k++) {
        const v = h[d * 24 + k];
        if (v == null) throw new Error(`no soil moisture value for ${days[d]}`);
        s += v;
      }
      rain[d] += r[d] / n;
      soil[d] += s / 24 / n;
    }
  }
  const sum = (a, b) => rain.slice(a, b).reduce((x, y) => x + y, 0);
  return { rain7: sum(WINDOW - 7, WINDOW), rain30: sum(0, WINDOW), soil: soil[WINDOW - 1], rain, soilSeries: soil, days };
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
export function findBasin(geojson, lon, lat) {
  for (const f of geojson.features) {
    const g = f.geometry, polys = g.type === "Polygon" ? [g.coordinates] : g.coordinates;
    if (polys.some(rings => inPolygon(rings, lon, lat))) return f.properties;
  }
  return null;
}
