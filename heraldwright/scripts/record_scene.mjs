#!/usr/bin/env node
// Record an animated HTML scene to a silent video with Playwright.
// Usage: node record_scene.mjs <scene.html> <out.webm> --size 1080x1920 --seconds 6
//        node record_scene.mjs <scene.html> <out.mp4>  --size 1080x1920 --seconds 30 --fps 30
// With --fps the scene is rendered frame by frame (no dropped frames, smooth motion) and encoded
// with ffmpeg to H.264: every CSS animation/transition is paused and seeked to each frame's time,
// or, if the page defines window.__seek(seconds), that is called instead.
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
const fps = args.includes("--fps") ? Number(opt("--fps", "30")) : 0;

const toolsDir = process.env.HERALDWRIGHT_TOOLS || path.join(os.homedir(), ".heraldwright-tools");
const require = createRequire(path.join(toolsDir, "noop.js"));
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  console.error(`Playwright not found in ${toolsDir}. Run check_tools.py for the install command.`);
  process.exit(2);
}

let browser;
try {
  browser = await chromium.launch();
} catch {
  browser = await chromium.launch({ channel: "chrome" });
}

if (fps) {
  const { spawn } = await import("node:child_process");
  const page = await (await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 })).newPage();
  await page.goto("file://" + path.resolve(src));
  await page.evaluate(() => document.fonts.ready);
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  const enc = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-framerate", String(fps), "-c:v", "png", "-i", "-",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-movflags", "+faststart", path.resolve(out)],
    { stdio: ["pipe", "inherit", "inherit"] });
  const total = Math.round(seconds * fps);
  for (let i = 0; i < total; i++) {
    await page.evaluate((t) => {
      if (typeof window.__seek === "function") return window.__seek(t);
      for (const a of document.getAnimations()) { a.pause(); a.currentTime = t * 1000; }
    }, i / fps);
    const png = await page.screenshot({ type: "png" });
    if (!enc.stdin.write(png)) await new Promise((r) => enc.stdin.once("drain", r));
  }
  enc.stdin.end();
  const code = await new Promise((r) => enc.on("close", r));
  await browser.close();
  if (code !== 0) { console.error("ffmpeg failed"); process.exit(1); }
  console.log(`OK ${out} ${w}x${h} ${seconds}s ${fps}fps (${total} frames)`);
  process.exit(0);
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "hw-rec-"));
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
