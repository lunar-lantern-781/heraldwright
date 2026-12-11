#!/usr/bin/env python3
"""Check which content tools are available. Never installs anything.

Usage: python3 check_tools.py
Exit: 0 = images and video both possible, 1 = something is missing (images may still work).
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import find_browser  # noqa: E402

TOOLS_DIR = os.environ.get("HERALDWRIGHT_TOOLS", os.path.expanduser("~/.heraldwright-tools"))


def node_module(name):
    node = shutil.which("node")
    if not node:
        return False
    env = dict(os.environ, NODE_PATH=os.path.join(TOOLS_DIR, "node_modules"))
    r = subprocess.run([node, "-e", f"require.resolve('{name}')"], capture_output=True, env=env)
    return r.returncode == 0


def main():
    rows = [
        ("Browser for images (Chrome/Chromium/Edge)", bool(find_browser()), "install Google Chrome"),
        ("Node.js", bool(shutil.which("node")), "install Node.js from nodejs.org"),
        ("Playwright library (records scenes)", node_module("playwright"),
         f"npm install --prefix {TOOLS_DIR} playwright"),
        ("ffmpeg (joins clips, audio, captions)", bool(shutil.which("ffmpeg")),
         "brew install ffmpeg  (macOS) or your package manager"),
    ]
    tts = []
    venv_py = os.path.join(TOOLS_DIR, "venv", "bin", "python")
    if os.path.exists(venv_py) and subprocess.run([venv_py, "-c", "import kokoro"], capture_output=True).returncode == 0:
        tts.append("kokoro (tools venv)")
    tts += [n for n in ("piper", "say") if shutil.which(n)]
    for label, ok, fix in rows:
        print(f"  {'OK     ' if ok else 'MISSING'} {label}" + ("" if ok else f"  →  {fix}"))
    print(f"  {'OK     ' if tts else 'MISSING'} Text-to-speech engines: {', '.join(tts) if tts else 'none'}"
          + ("" if tts else "  →  see templates/voice.md for options"))
    if tts and all(t == "say" for t in tts):
        print("           note: macOS 'say' voices sound robotic; a better local engine is recommended for narration")
    images_ok = rows[0][1]
    video_ok = all(ok for _, ok, _ in rows) and bool(tts)
    print(f"Images: {'ready' if images_ok else 'not ready'} · Video: {'ready' if video_ok else 'not ready'}")
    return 0 if images_ok and video_ok else 1


if __name__ == "__main__":
    sys.exit(main())
