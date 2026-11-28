// node tests/whatif.test.mjs : checks site/whatif.js against the Python pipeline on real cached Open-Meteo responses.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { plan, requestUrl, inputsFrom, makeModel, features, percentile, levelOf, findBasin, findBasins,
         cellKey, cellPoints, localUrl, rain7From, rainShare, zoneLift, addDays, planSeries, IFS_BACK, seriesFrom, inputsAt,
         scoredDays } from "../site/whatif.js";

const site = JSON.parse(readFileSync(new URL("../site/data/basins.json", import.meta.url)));
const model = makeModel(JSON.parse(readFileSync(new URL("../site/data/model.json", import.meta.url))));
const geo = JSON.parse(readFileSync(new URL("../site/data/basins.geojson", import.meta.url)));
const cases = JSON.parse(readFileSync(new URL("./whatif_fixture.json", import.meta.url)));
const B = new Map(site.basins.map(b => [b.id, b]));
let failures = 0;
const check = (name, fn) => { try { fn(); console.log("ok  ", name); } catch (e) { failures++; console.log("FAIL", name, "-", e.message); } };

check("source plan by date", () => {
  const today = "2026-11-14";
  assert.equal(plan("2026-11-01", today).source, "era5");
  assert.equal(plan("2026-11-09", today).source, "ifs");
  assert.equal(plan("2026-11-23", today).source, "ifs");
  assert.equal(plan("2026-11-24", today), null);
  assert.deepEqual([plan("2013-01-29", today).start, plan("2013-01-29", today).end], ["2012-12-31", "2013-01-29"]);
  assert.match(requestUrl([[-6.25, 106.75]], plan("2013-01-29", today)), /archive-api.*models=era5_seamless.*|models=era5_seamless/);
});

let maxIn = 0, maxP = 0, maxPct = 0, levelDiff = 0;
for (const c of cases) {
  const b = B.get(c.basin), p = { source: "era5", start: c.start, end: c.end };
  const x = inputsFrom(c.response, p);
  maxIn = Math.max(maxIn, Math.abs(x.rain7 - c.expect.rain7), Math.abs(x.rain30 - c.expect.rain30), Math.abs(x.soil - c.expect.soil) * 1000);
  const s = model(features(b, x.rain7, x.rain30, x.soil));
  maxP = Math.max(maxP, Math.abs(s - c.expect.p));
  const pct = percentile(b, site.record_quantiles, s);
  maxPct = Math.max(maxPct, Math.abs(pct - c.expect.pct_site));
  if (levelOf(site.levels, pct) !== levelOf(site.levels, c.expect.pct_site)) levelDiff++;
}
check(`inputs match Python on ${cases.length} real responses (max diff ${maxIn.toExponential(1)})`, () => assert.ok(maxIn < 1e-6));
check(`scores match scikit-learn (max diff ${maxP.toExponential(1)})`, () => assert.ok(maxP < 1e-5));
check(`percentiles match the Python lookup on the stored record (max diff ${maxPct.toExponential(1)})`, () => assert.ok(maxPct < 1e-6));
check(`levels agree (${cases.length - levelDiff}/${cases.length})`, () => assert.equal(levelDiff, 0));

check("missing values are errors, not zero rain", () => {
  const c = cases[0], bad = structuredClone(c.response);
  bad[0].daily.precipitation_sum[5] = null;
  assert.throws(() => inputsFrom(bad, { source: "era5", start: c.start, end: c.end }), /tidak ada nilai hujan/);
});
check("timeline series: leading gaps shorten it, the scored day is unchanged, a gap inside a window is an error", () => {
  const c = cases[0], k = 5, p = { source: "era5", start: addDays(c.start, -k), end: c.end };
  const long = structuredClone(c.response).map(L => ({
    daily: { time: [...Array(k)].map((_, d) => addDays(c.start, d - k)).concat(L.daily.time), precipitation_sum: Array(k).fill(null).concat(L.daily.precipitation_sum) },
    hourly: { soil_moisture_0_to_7cm: Array(k * 24).fill(null).concat(L.hourly.soil_moisture_0_to_7cm) } }));
  const s = seriesFrom(long, p);
  assert.deepEqual(scoredDays(s), [s.days.length - 1]);
  assert.deepEqual(inputsAt(s, s.days.length - 1), inputsFrom(c.response, { source: "era5", start: c.start, end: c.end }));
  s.rain[s.days.length - 3] = null;
  assert.deepEqual(scoredDays(s), []);
  assert.throws(() => inputsAt(s, s.days.length - 1), /tidak ada nilai hujan/);
  const today = "2026-11-28";
  assert.equal(planSeries("2026-11-24", today, 60).start, addDays(today, -IFS_BACK));      // IFS: held at 90 days back
  assert.equal(planSeries("2026-11-27", today, 60).start, "2026-08-31");                  // IFS within reach: not held
  assert.equal(planSeries("2021-01-14", today, 60).start, "2020-10-18");                  // ERA5: 60 days plus 29 before
});
check("point to basin lookup", () => {
  assert.equal(findBasin(geo, 106.85, -6.2)?.id, 5060008510);    // Jakarta
  assert.equal(findBasin(geo, 110.0, -5.0), null);                 // the middle of the Java Sea
  assert.equal(findBasin(geo, 101.7, 3.1), null);                  // Kuala Lumpur, outside Indonesia
  assert.ok(findBasins(geo, 106.85, -6.2).some(h => h.id === 5060008510));   // every unit that holds the point (units nest)
  assert.deepEqual(findBasins(geo, 110.0, -5.0), []);
});
check("local rain: cell, sample points, request and share of days", () => {
  const cells = JSON.parse(readFileSync(new URL("../site/data/cells.json", import.meta.url)));
  assert.equal(cellKey(-6.2, 106.85), "-25,427");                  // the Jakarta cell, centred on -6.25, 106.75
  const pts = cellPoints(-6.2, 106.85);
  assert.equal(pts.length, 9);
  assert.deepEqual(pts[4], [-6.25, 106.75]);
  assert.ok(pts.every(([la, lo]) => cellKey(la, lo) === "-25,427"));
  assert.match(localUrl(pts, plan("2007-02-02", "2026-11-14")),
    /archive-api.*cell_selection=nearest&start_date=2007-01-27&end_date=2007-02-02&models=era5$/);
  assert.equal(rain7From([{ daily: { precipitation_sum: [1, 2, 3, 4, 5, 6, 7] } }, { daily: { precipitation_sum: [0, 0, 0, 0, 0, 0, 0] } }]), 14);
  assert.throws(() => rain7From([{ daily: { precipitation_sum: [1, 2, null, 4, 5, 6, 7] } }]), /tidak lengkap/);
  const q = cells.cells["-25,427"], k = cells.levels.indexOf(0.99);
  assert.ok(Math.abs(rainShare(cells, "-25,427", q[k] / 10) - 0.99) < 1e-9);
  assert.equal(rainShare(cells, "-25,427", 0), 0);
  assert.equal(rainShare(cells, "-25,427", 9999), 1);
  assert.equal(rainShare(cells, "0,0", 10), null);                 // no such cell
});
check("percentage bands: shares add up and match the tested levels", () => {
  const sat = site.bands.satellite;
  assert.ok(Math.abs(zoneLift(sat, 0, 1).share - 1) < 0.005);
  assert.ok(Math.abs(zoneLift(sat, 0.8, 1).share - site.reach.Elevated) < 0.005);
  assert.ok(Math.abs(zoneLift(sat, 0.99, 1).share - site.reach["Very high"]) < 0.005);
  assert.ok(Math.abs(zoneLift(sat, 0, 0.7).lift - (sat.bands[0].flood_share + sat.bands[1].flood_share) / 0.7) < 1e-9);
  for (const t of Object.values(site.bands)) assert.ok(zoneLift(t, 0, 0.7).lift < 1 && zoneLift(t, 0.99, 1).lift > 3);
});
console.log(failures ? `${failures} failing` : "all passed");
process.exit(failures ? 1 : 0);
