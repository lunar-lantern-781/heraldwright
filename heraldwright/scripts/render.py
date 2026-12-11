#!/usr/bin/env python3
"""Render a self-contained HTML file to a PNG of an exact size with headless Chrome or Chromium.

Usage: python3 render.py <page.html> <out.png> --size 1080x1350 [--scale 1]
Exit: 0 = rendered at the requested size, 1 = wrong size or render failed, 2 = no browser / bad input.
"""
import os
import shutil
import struct
import subprocess
import sys

CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


def find_browser():
    env = os.environ.get("HERALDWRIGHT_BROWSER")
    if env and os.path.exists(env):
        return env
    for c in CANDIDATES:
        if os.path.exists(c):
            return c
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    return None


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def main(argv):
    if len(argv) < 3 or "--size" not in argv:
        print(__doc__)
        return 2
    src, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    try:
        w, h = (int(x) for x in argv[argv.index("--size") + 1].lower().split("x"))
    except ValueError:
        print("ERROR: --size must look like 1080x1350")
        return 2
    scale = int(argv[argv.index("--scale") + 1]) if "--scale" in argv else 1
    if not os.path.exists(src):
        print(f"ERROR: {src} not found")
        return 2
    browser = find_browser()
    if not browser:
        print("ERROR: no Chrome, Chromium or Edge found; set HERALDWRIGHT_BROWSER to its path")
        return 2
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    cmd = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
           f"--force-device-scale-factor={scale}", f"--window-size={w},{h}",
           "--virtual-time-budget=3000", f"--screenshot={out}", "file://" + src]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    if not os.path.exists(out):
        print("ERROR: the browser did not write a screenshot")
        return 1
    size = png_size(out)
    want = (w * scale, h * scale)
    if size != want:
        print(f"ERROR: rendered {size}, expected {want}")
        return 1
    print(f"OK {out} {size[0]}x{size[1]} {os.path.getsize(out)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
