#!/usr/bin/env node
// Record an animated HTML scene to a silent .webm video with Playwright.
// Usage: node record_scene.mjs <scene.html> <out.webm> --size 1080x1920 --seconds 6
// Needs the Playwright library (see check_tools.py). Uses the installed Chrome if Playwright's own
// browsers are not downloaded.
import { createRequire } from "node:module";
import path from "node:path";
import fs from "node:fs";
import os from "node:os";

const args = process.argv.slice(2);
if (args.length < 2) {
  console.error("usage: node record_scene.mjs <scene.html> <out.webm> --size WxH --seconds N");
  process.exit(2);
}
const [src, out] = args;
const opt = (name, dflt) => (args.includes(name) ? args[args.indexOf(name) + 1] : dflt);
const [w, h] = opt("--size", "1080x1920").split("x").map(Number);
const seconds = Number(opt("--seconds", "6"));

const toolsDir = process.env.HERALDWRIGHT_TOOLS || path.join(os.homedir(), ".heraldwright-tools");
const require = createRequire(path.join(toolsDir, "noop.js"));
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  console.error(`Playwright not found in ${toolsDir}. Run check_tools.py for the install command.`);
  process.exit(2);
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "hw-rec-"));
let browser;
try {
  browser = await chromium.launch();
} catch {
  browser = await chromium.launch({ channel: "chrome" });
}
const context = await browser.newContext({
  viewport: { width: w, height: h },
  deviceScaleFactor: 1,
  recordVideo: { dir: tmp, size: { width: w, height: h } },
});
const page = await context.newPage();
await page.goto("file://" + path.resolve(src));
await page.waitForTimeout(seconds * 1000);
const video = page.video();
await context.close();
await browser.close();
fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
fs.copyFileSync(await video.path(), path.resolve(out));
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`OK ${out} ${w}x${h} ${seconds}s`);
