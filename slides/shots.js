// Screenshots for the deck, taken from the site served locally:
//   cd caravan/site && python -m http.server 47822 --bind 127.0.0.1      (in another terminal)
//   node shots.js                                                          (needs Chrome and Node 22+)
// Each shot waits for its content, then captures one element (optionally only down to another element's top).
const { spawn } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const BASE = process.env.SITE || "http://127.0.0.1:47822";
const PORT = 9333;
const SHOTS = [
  { out: "situs-jakarta-2007.png", url: "/?lat=-6.2&lon=106.85&date=2007-02-02", width: 560, sel: "#panel", until: "#panel dl.facts",
    ready: "/Hujan 7 hari di sekitar titik ini/.test(document.querySelector('#panel')?.innerText || '')" },
  { out: "situs-kalsel-2021.png", url: "/?lat=-3.32&lon=114.6&date=2021-01-14", width: 560, sel: "#panel", until: "#panel dl.facts",
    ready: "/Hujan 7 hari di sekitar titik ini/.test(document.querySelector('#panel')?.innerText || '')" },
  { out: "atlas-peta.png", url: "/atlas/", width: 1180, sel: "#map", ready: "!!document.querySelector('#map .leaflet-pane') && document.querySelector('#hero-figure').textContent.trim() !== ''", settle: 4000 },
];

(async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "deck-shots-"));   // never the visitor's own Chrome profile
  const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, "--remote-allow-origins=*", `--user-data-dir=${profile}`,
    "--no-first-run", "--hide-scrollbars", "about:blank"], { stdio: "ignore" });
  try {
    let target;
    for (let i = 0; i < 50 && !target; i++) {
      await new Promise(r => setTimeout(r, 200));
      target = await fetch(`http://127.0.0.1:${PORT}/json/list`).then(r => r.json()).then(l => l.find(t => t.type === "page")).catch(() => null);
    }
    if (!target) throw new Error("Chrome did not start");
    const ws = new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = bad; });
    let id = 0;
    const waiting = new Map();
    ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && waiting.has(d.id)) { waiting.get(d.id)(d); waiting.delete(d.id); } };
    const send = (method, params = {}) => new Promise((ok, bad) => {
      waiting.set(++id, d => (d.error ? bad(new Error(`${method}: ${d.error.message}`)) : ok(d.result)));
      ws.send(JSON.stringify({ id, method, params }));
    });
    const evaluate = async expr => (await send("Runtime.evaluate", { expression: expr, returnByValue: true })).result.value;

    await send("Page.enable");
    await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "light" }] });
    for (const s of SHOTS) {
      await send("Emulation.setDeviceMetricsOverride", { width: s.width, height: 1400, deviceScaleFactor: 3, mobile: false });
      await send("Page.navigate", { url: BASE + s.url });
      let ok = false;
      for (let i = 0; i < 120 && !ok; i++) { await new Promise(r => setTimeout(r, 500)); ok = await evaluate(s.ready).catch(() => false); }
      if (!ok) throw new Error(`${s.out}: the page never showed what the shot waits for`);
      await new Promise(r => setTimeout(r, s.settle || 800));                   // let the map and fonts settle
      const box = JSON.parse(await evaluate(`(() => { const r = document.querySelector(${JSON.stringify(s.sel)}).getBoundingClientRect();
        const u = ${s.until ? `document.querySelector(${JSON.stringify(s.until)}).getBoundingClientRect().top - 6` : "r.bottom"};
        return JSON.stringify({ x: r.left + scrollX, y: r.top + scrollY, width: r.width, height: u - r.top }); })()`));
      const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { ...box, scale: 1 } });
      fs.writeFileSync(path.join(__dirname, "assets", s.out), Buffer.from(shot.data, "base64"));
      console.log(s.out, Math.round(box.width), "x", Math.round(box.height), "css px");
    }
    await send("Browser.close").catch(() => {});
  } finally {
    chrome.kill();
  }
})().catch(e => { console.error(e.message); process.exit(1); });
