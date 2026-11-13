import { plan, requestUrl, inputsFrom, makeModel, features, percentile, levelOf, wetnessPct, findBasin, addDays } from "./whatif.js";

const $ = id => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
const nf = new Intl.NumberFormat("en", { maximumFractionDigits: 0 });
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const today = () => new Date().toISOString().slice(0, 10);
const pctTxt = v => (v * 100).toFixed(v >= 0.995 && v < 1 ? 1 : 0) + "%";
const LV_COLOR = { "Very high": "--vhigh", "High": "--high", "Elevated": "--elevated", "Typical": "--typical" };

const [site, modelJson, geo] = await Promise.all(["data/basins.json", "data/model.json", "data/basins.geojson"].map(f => fetch(f).then(r => r.json())));
const model = makeModel(modelJson), B = new Map(site.basins.map(b => [b.id, b]));
const name = b => b.city ? `${b.city} area · ${b.island}` : `${b.province} · ${b.island}`;

// ---------- notes ----------
const model_row = site.results.find(r => r.method === "model");
[
  `The model is a gradient-boosted classifier trained on ${nf.format(site.n_train_floods)} days when satellites mapped a river flood somewhere outside Indonesia. It reads rain over the last 7 and 30 days and topsoil moisture, each scaled to the basin's own 1999–2026 record, plus basin size and climate.`,
  `Tested on Indonesia, which it never saw: the 416 days satellites mapped floods in these basins ranked, on average, above ${Math.round(model_row["mean rank"] * 100)}% of ordinary days, and ${pctTxt(model_row["top 5%"])} fell in their basin's top 5%. Most of the skill comes from how wet the basin already is.`,
  `Weather is averaged over up to nine points inside the basin. Dates more than five days ago use ERA5 reanalysis, the data family the model learned from; recent and future dates use the ECMWF IFS forecast. Checked against the training data, live inputs gave the same level ${pctTxt(site.agreement.era5)} of the time with ERA5 and ${pctTxt(site.agreement.ifs)} with IFS.`,
  "It rates the whole basin (median size 5,500 km²), not a street. It knows nothing about drains, dams, tides or river size, and it is not a forecast of where water will go.",
  "It ranks how flood-prone conditions are; it is not a probability and not a warning. Mapped floods after 2016 are not in the Indonesian test data, so recent results are unverified model output.",
  (() => {
    const tested = site.basins.filter(b => b.tested).length, extra = site.basins.length - tested;
    return `Covers ${site.basins.length} of Indonesia's 231 level-6 river basins. The ${tested} where satellites mapped floods between 2002 and 2016 were used to test the model; the other ${extra} have no mapped floods to test against and use the same method. Each basin's reference record (1999–2021) comes from the Open-Meteo archive, the same source as the live weather.`;
  })(),
].forEach(t => $("notes").append(el("li", t)));

// ---------- map ----------
const map = L.map("map", { zoomSnap: 0.5, minZoom: 4 }).fitBounds([[-11, 95], [6, 141]]);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 12, attribution: "© OpenStreetMap contributors" }).addTo(map);
const styleOf = f => ({ color: f.properties.ok ? css("--basin") : css("--off"), weight: 1, fillOpacity: f.properties.ok ? 0.18 : 0.12, fillColor: f.properties.ok ? css("--basin") : css("--off") });
const layers = new Map();
L.geoJSON(geo, { style: styleOf, onEachFeature: (f, layer) => layers.set(f.properties.id, layer) }).addTo(map);
let marker = null, selected = null;
map.on("click", e => choose(e.latlng.lat, e.latlng.lng));

// ---------- controls ----------
const dateInput = $("date");
dateInput.min = "1950-02-01"; dateInput.max = addDays(today(), 9); dateInput.value = today();
const hint = () => {
  const p = plan(dateInput.value, today());
  $("source-hint").textContent = !p ? "Pick a date up to nine days ahead." : p.source === "era5" ? "Weather: ERA5 reanalysis" : "Weather: ECMWF IFS forecast and analysis";
};
dateInput.addEventListener("change", () => { hint(); if (selected) run(); });
$("today").addEventListener("click", () => { dateInput.value = today(); hint(); if (selected) run(); });
hint();

let searchTimer = null;
$("q").addEventListener("input", e => {
  clearTimeout(searchTimer);
  const q = e.target.value.trim();
  if (q.length < 3) { $("results").hidden = true; return; }
  searchTimer = setTimeout(async () => {
    try {
      const r = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(q)}&count=8&language=en&countryCode=ID`).then(r => r.json());
      const list = $("results"); list.replaceChildren();
      (r.results || []).forEach(x => {
        const b = el("button", [x.name, x.admin2, x.admin1].filter(Boolean).join(", ")); b.type = "button";
        b.addEventListener("click", () => { list.hidden = true; $("q").value = x.name; map.setView([x.latitude, x.longitude], 8); choose(x.latitude, x.longitude); });
        const li = el("li"); li.append(b); list.append(li);
      });
      list.hidden = !(r.results || []).length;
    } catch { $("results").hidden = true; }
  }, 300);
});

// ---------- prediction ----------
function choose(lat, lon) {
  if (marker) marker.remove();
  marker = L.circleMarker([lat, lon], { radius: 6, color: css("--accent"), weight: 2, fillOpacity: 0.9 }).addTo(map);
  const hit = findBasin(geo, lon, lat);
  if (selected && layers.get(selected.id)) layers.get(selected.id).setStyle({ weight: 1 });
  selected = null;
  const P = $("panel"); P.replaceChildren();
  if (!hit) return P.append(el("p", "That point is outside the mapped Indonesian river basins. Try a point on land in Indonesia.", "sub"));
  if (!hit.ok) return P.append(el("p", "This basin is not available yet: its weather history is still being computed. Blue basins work now.", "sub"));
  selected = B.get(hit.id);
  layers.get(hit.id)?.setStyle({ weight: 3 });
  history.replaceState(null, "", `?lat=${lat.toFixed(3)}&lon=${lon.toFixed(3)}&date=${dateInput.value}`);
  run();
}

let runId = 0;
async function run() {
  const b = selected, date = dateInput.value, p = plan(date, today()), id = ++runId;
  const P = $("panel"); P.replaceChildren(el("div", name(b), "place"));
  if (!p) return P.append(el("p", "Pick a date no more than nine days ahead.", "error"));
  const loading = el("p", null, "sub"); loading.append(el("span", null, "spinner"), document.createTextNode(`Fetching 30 days of weather for ${b.points.length} points in this basin…`));
  P.append(loading);
  let x;
  try {
    const r = await fetch(requestUrl(b.points, p));
    if (r.status === 429) throw new Error("Open-Meteo's free limit was reached for your connection. Try again in a minute.");
    if (!r.ok) throw new Error(`The weather service answered ${r.status}. Try again shortly.`);
    x = inputsFrom(await r.json(), p);
  } catch (e) {
    if (id === runId) { loading.remove(); P.append(el("p", e.message || "Could not reach the weather service.", "error")); }
    return;
  }
  if (id !== runId) return;
  loading.remove();
  render(b, p, x);
}

function result(b, rain7, rain30, soil) {
  const pct = percentile(b, site.record_quantiles, model(features(b, rain7, rain30, soil)));
  return { pct, level: levelOf(site.levels, pct) };
}

function render(b, p, x) {
  const P = $("panel");
  const out = el("div"); out.style.display = "grid"; out.style.gap = "0.35rem";
  const lv = el("div", null, "level"), dot = el("span", null, "dot"), lvt = el("span");
  lv.append(dot, lvt);
  const fig = el("div", null, "figure"), sentence = el("p", null, "sub"), reach = el("p", null, "note");
  out.append(lv, fig, sentence, reach);
  const show = (rain7, rain30, soil) => {
    const { pct, level } = result(b, rain7, rain30, soil);
    lvt.textContent = level; dot.style.background = `var(${LV_COLOR[level]})`;
    fig.replaceChildren(document.createTextNode(pctTxt(pct)), el("small", " of days"));
    const yrs = b.record_years || "1999–2026";
    sentence.textContent = pct >= 1 ? `More flood-prone than any day in this basin's ${yrs} record.`
      : `More flood-prone than ${pctTxt(pct)} of days in this basin's ${yrs} record.`;
    reach.textContent = level === "Typical" ? "Most days look like this." : `Indonesia's satellite-mapped flood days reached ${level.toLowerCase()} or above ${pctTxt(site.reach[level])} of the time in testing.`;
  };
  show(x.rain7, x.rain30, x.soil);

  const facts = el("dl", null, "facts");
  const fact = (k, v) => facts.append(el("dt", k), el("dd", v));
  fact("Rain, last 7 days", `${nf.format(x.rain7)} mm`);
  fact("Rain, last 30 days", `${nf.format(x.rain30)} mm`);
  fact("Topsoil wetness", `${nf.format(wetnessPct(b, x.soil))}% of this basin's range`);
  fact("Weather", `${p.source === "era5" ? "ERA5 reanalysis" : "ECMWF IFS"} · ${b.points.length} points`);
  fact("Window", `${p.start} to ${p.end}`);

  const cv = el("canvas"); cv.id = "rain"; cv.setAttribute("aria-label", "Daily rain over the 30 days, last 7 days highlighted");
  const cap = el("p", "Daily rain, basin average; the last 7 days in darker blue.", "note");

  const adjust = el("details"), sum = el("summary", "Adjust this scenario");
  adjust.append(sum);
  const sliders = [["Rain, last 7 days", "mm", x.rain7, Math.max(b.r7_max, x.rain7)], ["Rain, last 30 days", "mm", x.rain30, Math.max(b.r30_max, x.rain30)], ["Topsoil wetness", "%", wetnessPct(b, x.soil), 100]]
    .map(([label, unit, v, max]) => {
      const box = el("div", null, "slider"), top = el("div", null, "top"), out = el("output"), s = el("input");
      s.type = "range"; s.min = 0; s.max = String(Math.ceil(max)); s.step = 1; s.value = String(Math.round(v));
      s.setAttribute("aria-label", label);
      top.append(el("span", label), out); box.append(top, s); adjust.append(box);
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
else $("panel").append(el("div", "Pick a river basin", "place"),
  el("p", "Click a blue basin on the map, or search a place above. The result shows how flood-prone that basin is on the chosen date compared with every day in its own reference record.", "sub"));
