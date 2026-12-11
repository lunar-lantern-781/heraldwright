#!/usr/bin/env python3
"""Narrate text with Kokoro (local, no cloning) into a WAV file.

Run with the tools environment's Python:
  ~/.heraldwright-tools/venv/bin/python speak.py <text-file> <out.wav> --voice am_michael [--speed 1.0] [--lang a]
--lang: a = American English, b = British English. Voice ids: see templates/voice.md.
Line breaks and blank lines in the text file become natural pauses.
"""
import os
import sys

os.environ.setdefault("HF_HOME", os.path.join(os.path.expanduser("~/.heraldwright-tools"), "hf-cache"))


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
    text = open(src).read().strip()
    pipe = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    pause = np.zeros(int(24000 * 0.35), dtype=np.float32)
    chunks = []
    for para in [p.strip() for p in text.split("\n") if p.strip()]:
        for _, _, audio in pipe(para, voice=voice, speed=speed):
            chunks.append(audio.numpy() if hasattr(audio, "numpy") else audio)
        chunks.append(pause)
    audio = np.concatenate(chunks)
    sf.write(out, audio, 24000)
    print(f"OK {out} {len(audio) / 24000:.1f}s voice={voice} speed={speed}")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
