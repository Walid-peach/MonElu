const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawn } = require("child_process");

const USAGE = "node render.js <video-dir> events|stills|video [times...]";
const [, , dirArg, mode, ...rest] = process.argv;
if (!dirArg || !["events", "stills", "video"].includes(mode)) {
  console.error(USAGE);
  process.exit(2);
}
const DIR = path.resolve(dirArg);
const BUILD = path.join(DIR, "build");
const ENGINE = __dirname;
const FPS = 30;

function loadPlaywright() {
  const candidates = [process.env.PLAYWRIGHT_DIR, "playwright", path.join(DIR, "node_modules", "playwright"),
    path.join(ENGINE, "..", "..", "..", "..", "frontend", "node_modules", "playwright"),
    path.join(os.homedir(), "Desktop", "MonElu", "frontend", "node_modules", "playwright")].filter(Boolean);
  for (const c of candidates) {
    try { return require(c); } catch { }
  }
  console.error("Playwright not found. Run `npm i -D playwright` somewhere and set PLAYWRIGHT_DIR to its node_modules/playwright.");
  process.exit(1);
}

function headlessShell() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const cache = path.join(os.homedir(), "Library", "Caches", "ms-playwright");
  if (!fs.existsSync(cache)) return undefined;
  const shells = fs.readdirSync(cache).filter(d => d.startsWith("chromium_headless_shell-")).sort().reverse();
  for (const d of shells) {
    for (const arch of ["mac-arm64", "mac-x64", "linux"]) {
      const bin = path.join(cache, d, `chrome-headless-shell-${arch}`, "chrome-headless-shell");
      if (fs.existsSync(bin)) return bin;
    }
  }
  return undefined;
}

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, "utf8"));
}

function slidesWithBrand() {
  const slides = readJson(path.join(DIR, "slides.json"));
  const brandFile = path.join(ENGINE, "..", "brand.json");
  const brand = fs.existsSync(brandFile) ? readJson(brandFile) : {};
  slides.brand = Object.assign({}, brand.brand, slides.brand);
  slides.palette = Object.assign({}, brand.palette, slides.palette);
  return slides;
}

(async () => {
  const { chromium } = loadPlaywright();
  fs.mkdirSync(BUILD, { recursive: true });
  const slides = slidesWithBrand();
  const timing = readJson(path.join(BUILD, "timing.json"));
  const browser = await chromium.launch({ executablePath: headlessShell() });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.addInitScript(([s, t]) => { window.SLIDES = s; window.TIMING = t; }, [slides, timing]);
  await page.goto("file://" + path.join(ENGINE, "scenes.html"));
  const fontsOk = await page.evaluate(() => window.ready).catch(() => false);
  if (errors.length) {
    console.error("scenes.html failed:\n  " + errors.join("\n  "));
    process.exit(1);
  }
  if (!fontsOk) console.warn("warning: Inter or JetBrains Mono did not load; check the network");
  if (mode === "events") {
    const data = await page.evaluate(() => ({ total: window.TOTAL, start: window.START, events: window.EVENTS }));
    fs.writeFileSync(path.join(BUILD, "events.json"), JSON.stringify(data, null, 1));
    console.log(`events: ${data.events.length}, total ${data.total.toFixed(2)}s`);
  } else if (mode === "stills") {
    const out = path.join(BUILD, "stills");
    fs.rmSync(out, { recursive: true, force: true });
    fs.mkdirSync(out, { recursive: true });
    const times = rest.length ? rest.map(Number) : await page.evaluate(() => window.TOTAL).then(t => [0, t / 2, t - 0.1]);
    for (const t of times) {
      await page.evaluate(x => window.render(x), t);
      await page.screenshot({ path: path.join(out, `still_${t.toFixed(2).padStart(6, "0")}.png`) });
    }
    console.log(`stills: ${times.length} in ${out}`);
  } else {
    const total = await page.evaluate(() => window.TOTAL);
    const silent = path.join(BUILD, "silent.mp4");
    const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-i", "-",
      "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", silent],
    { stdio: ["pipe", "inherit", "inherit"] });
    const frames = Math.round(total * FPS);
    for (let f = 0; f < frames; f++) {
      await page.evaluate(x => window.render(x), f / FPS);
      const buf = await page.screenshot({ type: "png" });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
      if (f % (FPS * 10) === 0) process.stdout.write(`  frame ${f}/${frames}\n`);
    }
    ff.stdin.end();
    const code = await new Promise(r => ff.on("close", r));
    if (code !== 0) process.exit(code);
    console.log(`frames: ${frames}`);
  }
  await browser.close();
})();
