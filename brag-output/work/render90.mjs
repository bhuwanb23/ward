import { chromium } from "playwright-core";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const chrome = "C:/Program Files/Google/Chrome/Application/chrome.exe";
const fps = 30;
const total = 2700;
const mode = process.argv[2] || "all";
const stills = process.argv.slice(3).map(Number);

const start = Number(process.env.START_FRAME || 0);
const end = Number(process.env.END_FRAME || total);
const outDir = path.join(__dirname, mode === "stills" ? "stills90" : "frames90");
fs.mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch({
  executablePath: chrome,
  headless: true,
  timeout: 60000,
  args: [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
    "--disable-features=CalculateNativeWinOcclusion",
  ],
});

const page = await browser.newPage({
  viewport: { width: 1920, height: 1080 },
  deviceScaleFactor: 1,
});
page.setDefaultTimeout(60000);
await page.goto(pathToFileURL(path.join(__dirname, "scene90.html")).href, {
  waitUntil: "load",
});
await page.waitForFunction("window.__ready === true", null, { timeout: 20000 });
await page.evaluate(() => document.fonts.ready);

async function waitTwoFrames() {
  await page.evaluate(
    () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))
  );
}

async function shot(t, file) {
  await page.evaluate((value) => window.setTime(value), t);
  await waitTwoFrames();
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      await page.screenshot({
        path: file,
        type: "png",
        animations: "disabled",
        caret: "hide",
        timeout: 45000,
      });
      return;
    } catch (error) {
      console.error(`retry ${attempt} ${file}: ${error.message}`);
      if (attempt === 3) throw error;
      await page.reload({ waitUntil: "load" });
      await page.waitForFunction("window.__ready === true", null, { timeout: 20000 });
      await page.evaluate((value) => window.setTime(value), t);
      await waitTwoFrames();
    }
  }
}

if (mode === "stills") {
  for (const t of stills) {
    const file = path.join(outDir, `still-${t.toFixed(2)}.png`);
    await shot(t, file);
    console.log(file);
  }
} else {
  for (let i = start; i < end; i++) {
    const file = path.join(outDir, `${String(i).padStart(4, "0")}.png`);
    await shot(i / fps, file);
    if (i % 10 === 0) console.log(`frame ${i}/${end}`);
  }
  console.log(`rendered ${start}-${end - 1}`);
}

await Promise.race([
  browser.close().catch(() => {}),
  new Promise((resolve) => setTimeout(resolve, 2500)),
]);
process.exit(0);
