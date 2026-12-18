// film.mjs <url> <outdir> [--device desktop|phone] [--max 16] [--settle 3000] [--wait 900]
// Films a page at fixed scroll points: one frame per screen height, top to bottom, plus the very end.
// desktop = 1440x900, phone = 390x844 (touch, mobile UA, DPR 2 scaled to 1 for small files).
// Frames are named NNN-<y>.jpg so every variant is filmed at the same points.
import fs from "node:fs";
import { open, args, sleep } from "./lib.mjs";

const o = args(process.argv.slice(2), { device: "desktop", max: 16, settle: 3000, wait: 900 });
const [url, out] = o._;
if (!url || !out) { console.error("usage: film.mjs <url> <outdir> [--device desktop|phone]"); process.exit(2); }
fs.mkdirSync(out, { recursive: true });
const dev = o.device === "phone" ? { width: 390, height: 844, mobile: true } : { width: 1440, height: 900, mobile: false };
const { browser, page } = await open(url, { ...dev, settle: o.settle });
const H = await page.evaluate(() => document.documentElement.scrollHeight - innerHeight);
if (H < 100) {
  // the page drives its own scroll (inner scroller or virtual scroll): send wheel steps instead
  for (let i = 0; i < o.max; i++) {
    await page.screenshot({ path: `${out}/${String(i).padStart(3, "0")}-w${i * dev.height}.jpg`, type: "jpeg", quality: 74 });
    await page.mouse.move(dev.width / 2, dev.height / 2);
    for (let k = 0; k < 6; k++) { await page.mouse.wheel({ deltaY: dev.height / 6 }); await sleep(50); }
    await sleep(o.wait);
  }
  console.log(JSON.stringify({ device: o.device, height: "virtual", frames: o.max, note: "wheel mode" }));
  await browser.close(); process.exit(0);
}
const pts = [];
for (let y = 0; y <= H && pts.length < o.max; y += dev.height) pts.push(y);
if (H > 0 && pts[pts.length - 1] !== H) pts.push(H);
let i = 0;
for (const y of pts) {
  // wheel toward the point so scroll-driven code sees real scrolling, then pin it exactly
  const at = await page.evaluate(() => scrollY);
  for (let k = 1; k <= 6; k++) { await page.mouse.wheel({ deltaY: (y - at) / 6 }); await sleep(50); }
  await page.evaluate((y) => scrollTo(0, y), y); await sleep(o.wait);
  await page.evaluate((y) => scrollTo(0, y), y); await sleep(150);
  await page.screenshot({ path: `${out}/${String(i++).padStart(3, "0")}-${y}.jpg`, type: "jpeg", quality: 74 });
}
console.log(JSON.stringify({ device: o.device, height: H + dev.height, frames: i }));
await browser.close();
