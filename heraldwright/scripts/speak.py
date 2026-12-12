#!/usr/bin/env python3
"""Narrate text with Kokoro (local, no cloning) into a WAV file.

Run with the tools environment's Python:
  ~/.heraldwright-tools/venv/bin/python speak.py <text-file> <out.wav> --voice am_michael [--speed 1.0] [--pause 0.35] [--lang a]
--lang: a = American English, b = British English. Voice ids: see templates/voice.md.
Each line becomes one phrase; --pause is the gap in seconds between lines (0.25 for a brisk reel,
0.5 for a calm explainer). A blank line ends a thought and gets twice the gap, which sounds more natural
than equal gaps everywhere. Kokoro's own silence at each phrase's edges is trimmed so gaps are exact.
--voice may blend voices by weight, e.g. am_liam:0.7,am_eric:0.3 (same language prefix only).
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


def blend(pipe, spec):
    """'am_liam' -> 'am_liam'; 'am_liam:0.7,am_eric:0.3' -> weighted voice tensor."""
    if "," not in spec and ":" not in spec:
        return spec
    pairs = [(p.split(":")[0], float(p.split(":")[1]) if ":" in p else 1.0) for p in spec.split(",")]
    total = sum(w for _, w in pairs)
    return sum(pipe.load_voice(v) * (w / total) for v, w in pairs)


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
    lang = argv[argv.index("--lang") + 1] if "--lang" in argv else voice.split(":")[0][0]
    gap = float(argv[argv.index("--pause") + 1]) if "--pause" in argv else 0.35
    text = open(src).read().strip()
    pipe = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    style = blend(pipe, voice)
    chunks = []
    for line in text.split("\n"):
        if not line.strip():
            if chunks:
                chunks.append(np.zeros(int(24000 * gap), dtype=np.float32))  # thought break: one extra gap
            continue
        parts = [a.numpy() if hasattr(a, "numpy") else np.asarray(a) for _, _, a in pipe(line.strip(), voice=style, speed=speed)]
        chunks.append(trim(np.concatenate(parts)))
        chunks.append(np.zeros(int(24000 * gap), dtype=np.float32))
    audio = np.concatenate(chunks[:-1])
    sf.write(out, audio, 24000)
    print(f"OK {out} {len(audio) / 24000:.1f}s voice={voice} speed={speed}")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
