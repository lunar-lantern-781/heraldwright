#!/usr/bin/env python3
"""Narrate text with Kokoro (local, no cloning) into a WAV file.

Run with the tools environment's Python:
  ~/.heraldwright-tools/venv/bin/python speak.py <text-file> <out.wav> --voice am_michael [--speed 1.0] [--pause 0.35] [--lang a]
--lang: a = American English, b = British English. Voice ids: see templates/voice.md.
Each line becomes one phrase; --pause is the gap in seconds between lines (0.25 for a brisk reel,
0.5 for a calm explainer). Kokoro's own silence at each phrase's edges is trimmed so the gap is exact.
"""
import os
import sys

os.environ.setdefault("HF_HOME", os.path.join(os.path.expanduser("~/.heraldwright-tools"), "hf-cache"))


def trim(a, level=0.01, keep=0.04):
    """Cut leading and trailing near-silence, keeping a short natural edge."""
    import numpy as np
    loud = np.flatnonzero(np.abs(a) > level)
    if not loud.size:
        return a
    pad = int(24000 * keep)
    return a[max(0, loud[0] - pad): loud[-1] + pad]


def main(argv):
    if len(argv) < 2 or "--voice" not in argv:
        print(__doc__)
        return 2
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline
    src, out = argv[0], argv[1]
    voice = argv[argv.index("--voice") + 1]
    speed = float(argv[argv.index("--speed") + 1]) if "--speed" in argv else 1.0
    lang = argv[argv.index("--lang") + 1] if "--lang" in argv else voice[0]
    gap = float(argv[argv.index("--pause") + 1]) if "--pause" in argv else 0.35
    text = open(src).read().strip()
    pipe = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    pause = np.zeros(int(24000 * gap), dtype=np.float32)
    chunks = []
    for para in [p.strip() for p in text.split("\n") if p.strip()]:
        parts = [a.numpy() if hasattr(a, "numpy") else np.asarray(a) for _, _, a in pipe(para, voice=voice, speed=speed)]
        chunks.append(trim(np.concatenate(parts)))
        chunks.append(pause)
    audio = np.concatenate(chunks[:-1])
    sf.write(out, audio, 24000)
    print(f"OK {out} {len(audio) / 24000:.1f}s voice={voice} speed={speed}")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
