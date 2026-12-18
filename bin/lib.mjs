// Shared headless Chrome launcher for Candid's filming and checking scripts.
// Adapted from the site-clone kit (18 Dec 2026). Set CHROME to override the browser path.
import fs from "node:fs";
import puppeteer from "puppeteer-core";

const CANDIDATES = [
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
];
export const CHROME = process.env.CHROME || CANDIDATES.find((p) => fs.existsSync(p));
const UA_DESKTOP = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";
const UA_PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1";

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export function args(argv, defaults) {
  const o = { ...defaults, _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2), v = argv[i + 1];
      if (v === undefined || v.startsWith("--")) o[k] = true;
      else { o[k] = isNaN(+v) ? v : +v; i++; }
    } else o._.push(a);
  }
  return o;
}

export async function open(url, { width = 1440, height = 900, mobile = false, settle = 3000, gpu = true, reducedMotion = false } = {}) {
  if (!CHROME) throw new Error("Chrome not found; set CHROME");
  const flags = ["--hide-scrollbars", "--autoplay-policy=no-user-gesture-required", "--mute-audio"];
  if (gpu) flags.push("--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist");
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: "new", args: flags, protocolTimeout: 240000 });
  const page = await browser.newPage();
  await page.setUserAgent(mobile ? UA_PHONE : UA_DESKTOP);
  await page.setViewport({ width, height, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: 1 });
  if (reducedMotion) await page.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
  const local = url.startsWith("file:") || url.includes("localhost");
  await page.goto(url, { waitUntil: local ? "load" : "domcontentloaded", timeout: 90000 })
    .catch((e) => console.error("goto:", String(e).slice(0, 120)));
  await sleep(settle);
  return { browser, page };
}
