// check.mjs <url> <out.json>: the checker's gates (no model). Pass or fail, with the numbers.
//  overflow    no horizontal overflow at 320, 390, 768, 1280, 1440 px
//  fps         frames per second at 8 scroll points on desktop (50+, or 25+ when WebGL is drawn in software)
//  still       under prefers-reduced-motion, two screenshots 1.5 s apart are identical (top and middle)
//  weight      bytes on first load, fonts and video counted apart (rest under 3 MB)
//  errors      uncaught page errors
//              fps is measured on this machine, so it is only trusted when the 1-minute load is below the core count.
//              A failure under higher load is marked retry, not fail (job 1, 18 Dec: load 128 on 15 cores gave 4 fps
//              to a page that measured 61 fps when the machine was quiet).
//  fonts       every heading's chosen font is a loaded web font, so Windows and Android see the same type
// Contrast over canvas can't be read from the DOM; judges look at it until a pixel check lands.
import fs from "node:fs";
import os from "node:os";
import { open, args, sleep } from "./lib.mjs";

const o = args(process.argv.slice(2), {});
const [url, out] = o._;
const res = { url, at: new Date().toISOString(), gates: {} };

// overflow at each width
const widths = [320, 390, 768, 1280, 1440], over = [];
for (const w of widths) {
  const { browser, page } = await open(url, { width: w, height: w < 800 ? 844 : 900, mobile: w < 800, settle: 1500, gpu: false });
  const r = await page.evaluate(() => {
    const W = innerWidth, sw = document.documentElement.scrollWidth;
    const bad = [...document.querySelectorAll("body *")].filter((el) => {
      const b = el.getBoundingClientRect(); return b.width > 0 && b.right > W + 1 && getComputedStyle(el).position !== "fixed";
    }).slice(0, 4).map((el) => `${el.tagName.toLowerCase()}${el.id ? "#" + el.id : ""}${el.className && typeof el.className === "string" ? "." + el.className.split(" ")[0] : ""} right=${Math.round(el.getBoundingClientRect().right)}`);
    return { sw, W, bad };
  });
  over.push({ width: w, scrollWidth: r.sw, ok: r.sw <= r.W + 1, culprits: r.sw > r.W + 1 ? r.bad : [] });
  await browser.close();
}
res.gates.overflow = { pass: over.every((x) => x.ok), widths: over };

// fps, weight and errors on desktop
{
  const { browser, page } = await open("about:blank", { settle: 0 });
  const errors = []; page.on("pageerror", (e) => errors.push(String(e).slice(0, 160)));
  const cdp = await page.createCDPSession(); await cdp.send("Network.enable");
  const types = {}; let bytes = { fonts: 0, video: 0, rest: 0 };
  cdp.on("Network.responseReceived", (e) => { types[e.requestId] = `${e.type} ${e.response.mimeType} ${e.response.url}`; });
  cdp.on("Network.loadingFinished", (e) => {
    const t = types[e.requestId] || "", n = e.encodedDataLength || 0;
    if (/Font|font\/|\.woff2?|\.ttf|\.otf/i.test(t)) bytes.fonts += n; else if (/Media|video\//i.test(t)) bytes.video += n; else bytes.rest += n;
  });
  await page.goto(url, { waitUntil: "load", timeout: 90000 }).catch(() => {});
  await sleep(4000);
  // file:// pages report no network bytes for the document itself; add the files on disk
  if (url.startsWith("file:")) {
    const dir = decodeURIComponent(new URL(url).pathname).replace(/\/[^/]*$/, "");
    const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((f) => f.isDirectory() ? walk(`${d}/${f.name}`) : [`${d}/${f.name}`]);
    for (const f of walk(dir)) { const n = fs.statSync(f).size; if (/\.(woff2?|ttf|otf)$/i.test(f)) bytes.fonts += n; else if (/\.(mp4|webm|mov)$/i.test(f)) bytes.video += n; else bytes.rest += n; }
  }
  const gl = await page.evaluate(() => [...document.querySelectorAll("canvas")].some((c) => { try { return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch { return false; } }));
  const H = await page.evaluate(() => document.documentElement.scrollHeight - innerHeight);
  const fps = [];
  for (let i = 0; i < 8; i++) {
    const y = Math.round((H * i) / 7);
    await page.evaluate((y) => scrollTo(0, y), y); await sleep(300);
    fps.push(await page.evaluate(() => new Promise((r) => { let n = 0; const t0 = performance.now(); const f = () => { n++; performance.now() - t0 < 1000 ? requestAnimationFrame(f) : r(n); }; requestAnimationFrame(f); })));
  }
  const floor = gl ? 25 : 50;
  const load1 = +os.loadavg()[0].toFixed(1), cpus = os.cpus().length, reliable = load1 < cpus;
  const ok = Math.min(...fps) >= floor;
  res.gates.fps = { pass: ok || !reliable, retry: !ok && !reliable, reliable, load1, cpus, floor, webgl: gl, min: Math.min(...fps), median: fps.slice().sort((a, b) => a - b)[4], at: fps };
  res.gates.weight = { pass: bytes.rest < 3e6, mb: { rest: +(bytes.rest / 1e6).toFixed(2), fonts: +(bytes.fonts / 1e6).toFixed(2), video: +(bytes.video / 1e6).toFixed(2) } };
  res.gates.errors = { pass: errors.length === 0, errors: errors.slice(0, 6) };
  const fonts = await page.evaluate(async () => {
    await document.fonts.ready;
    const loaded = new Set([...document.fonts].filter((f) => f.status === "loaded").map((f) => f.family.replace(/["']/g, "").toLowerCase()));
    const used = [...new Set([...document.querySelectorAll("h1,h2,h3,body")].map((el) => getComputedStyle(el).fontFamily.split(",")[0].replace(/["']/g, "").trim()))];
    return { loaded: [...loaded], used, system: used.filter((f) => !loaded.has(f.toLowerCase())) };
  });
  res.gates.fonts = { pass: fonts.system.length === 0, ...fonts };
  res.height = H + 900;
  await browser.close();
}

// reduced motion: is the page still?
{
  const { browser, page } = await open(url, { reducedMotion: true, settle: 2500, gpu: true });
  const H = await page.evaluate(() => document.documentElement.scrollHeight - innerHeight);
  const still = [];
  for (const y of [0, Math.round(H / 2)]) {
    await page.evaluate((y) => scrollTo(0, y), y); await sleep(1200);
    const a = await page.screenshot({ type: "png" }); await sleep(1500);
    const b = await page.screenshot({ type: "png" });
    still.push({ y, still: Buffer.compare(a, b) === 0 });
  }
  res.gates.reducedMotion = { pass: still.every((s) => s.still), points: still };
  await browser.close();
}

res.pass = Object.values(res.gates).every((g) => g.pass);
res.retry = Object.entries(res.gates).filter(([, g]) => g.retry).map(([k]) => k);
fs.writeFileSync(out, JSON.stringify(res, null, 1));
console.log(JSON.stringify({ pass: res.pass, retry: res.retry, ...Object.fromEntries(Object.entries(res.gates).map(([k, v]) => [k, v.pass])) }));
