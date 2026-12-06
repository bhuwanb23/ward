import puppeteer from "puppeteer-core";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const chrome = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const fps = 30;
const duration = 20;
const frameCount = fps * duration;

const mode = process.argv[2] || "all";
const times = process.argv.slice(3).map(Number);

const browser = await puppeteer.launch({
  executablePath: chrome,
  headless: "new",
  args: [
    "--no-sandbox",
    "--disable-gpu",
    "--disable-dev-shm-usage",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
    "--run-all-compositor-stages-before-draw",
  ],
});

const page = await browser.newPage();
page.setDefaultTimeout(60000);
await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(path.join(__dirname, "scene.html")).href, {
  waitUntil: "load",
});
await page.waitForFunction("window.__ready === true", { timeout: 15000 });
await page.evaluate(() => document.fonts.ready);

async function shot(t, file) {
  await page.evaluate((value) => window.setTime(value), t);
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  await page.screenshot({
    path: file,
    type: "png",
    omitBackground: false,
    captureBeyondViewport: false,
  });
}

if (mode === "stills") {
  const dir = path.join(__dirname, "stills");
  fs.mkdirSync(dir, { recursive: true });
  for (const t of times) {
    const file = path.join(dir, `still-${t.toFixed(2)}.png`);
    await shot(t, file);
    console.log(file);
  }
} else {
  const dir = path.join(__dirname, "frames");
  fs.mkdirSync(dir, { recursive: true });
  const start = Number(process.env.START_FRAME || 0);
  const end = Number(process.env.END_FRAME || frameCount);
  for (let i = start; i < end; i++) {
    const t = i / fps;
    const file = path.join(dir, `${String(i).padStart(4, "0")}.png`);
    await shot(t, file);
    if (i % 60 === 0) console.log(`frame ${i}/${end}`);
  }
  console.log(`rendered ${end - start} frames at ${fps}fps`);
}

await Promise.race([
  browser.close().catch(() => {}),
  new Promise((resolve) => setTimeout(resolve, 2500)),
]);
process.exit(0);
