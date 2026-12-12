#!/usr/bin/env python3
"""Narrate a script with Kokoro (local, no cloning) into a WAV file.

Run with the tools environment's Python:
  ~/.heraldwright-tools/venv/bin/python speak.py <script.txt> <out.wav> --voice am_liam
      [--speed 1.0] [--pause 0.28] [--tone light] [--lang a] [--timings lines.json]

Script markup (plain text, one phrase per line):
  line break    a short pause (--pause seconds)
  blank line    end of a thought: twice the pause
  *word*        emphasis: a small beat before it and a smooth lift in volume; the voice itself is untouched.
                Use it on one or two words a sentence at most, the ones a person would press on.
  |             a deliberate beat mid-sentence, without breaking the sentence's intonation
--voice       one voice id (templates/voice.md) or a weighted blend: am_liam:0.7,am_eric:0.3
--tone light  a gentle bass cut and a touch of clarity (needs ffmpeg)
--timings     write each line's start/end as JSON, plus an .srt with the same name, for captions
--lang        a = American English, b = British English, h = Hindi. Default: the voice's first letter.
Emphasis and beats need word timings, which Kokoro gives for English only; in other languages
they are dropped with a warning and the line is read plainly. Telugu: see templates/voice.md.
"""
import os
import re
import subprocess
import sys

os.environ.setdefault("HF_HOME", os.path.join(os.path.expanduser("~/.heraldwright-tools"), "hf-cache"))

RATE = 24000
BEAT = 0.16          # seconds of silence for "|" and before an emphasised word
EMPH_GAIN = 1.25     # emphasised words are about 2 dB louder, eased in and out (no pitch or tempo
                     # processing: cutting and stretching single words makes the voice break)
TONES = {"light": "highpass=f=90,equalizer=f=180:t=q:w=1.2:g=-4,equalizer=f=3200:t=q:w=1.5:g=2"}
MARK = re.compile(r"\*([^*]+)\*|\|")


def parse(line):
    """'It *refuses* to | close' -> ('It refuses to close', [(start, end)], [beat char offsets])."""
    clean, emph, beats, pos, after_beat = "", [], [], 0, False
    for m in MARK.finditer(line):
        seg = line[pos:m.start()]
        clean += seg.lstrip() if after_beat else seg
        after_beat = m.group(0) == "|"
        if after_beat:
            clean = clean.rstrip() + " "
            beats.append(len(clean))
        else:
            emph.append((len(clean), len(clean) + len(m.group(1))))
            clean += m.group(1)
        pos = m.end()
    rest = line[pos:]
    clean += rest.lstrip() if after_beat else rest
    return clean.rstrip(), emph, beats


def align(text, tokens):
    """Character span of each Kokoro token in text, found in order."""
    spans, cur = [], 0
    for t in tokens:
        i = text.find(t.text, cur) if t.text else -1
        spans.append((i, i + len(t.text)) if i >= 0 else (cur, cur))
        if i >= 0:
            cur = i + len(t.text)
    return spans


def ffmpeg(audio, filt):
    import numpy as np
    out = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                          "-af", filt, "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-"],
                         input=audio.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).copy()


def fade(a, ms=8):
    n = min(len(a) // 2, int(RATE * ms / 1000))
    if n:
        ramp = __import__("numpy").linspace(0, 1, n, dtype="float32")
        a[:n] *= ramp
        a[-n:] *= ramp[::-1]
    return a


def shape(audio, tokens, spans, emph, beats):
    """Insert beats at word edges and ease emphasised words up in volume; never cut inside a word."""
    import numpy as np
    gain = np.ones(len(audio), dtype=np.float32)
    ease = int(RATE * 0.04)
    for tok, (s, e) in zip(tokens, spans):
        if tok.start_ts is None or not any(s >= es and e <= ee for es, ee in emph):
            continue
        a, b = int(tok.start_ts * RATE), min(len(audio), int(tok.end_ts * RATE))
        lo, hi = max(0, a - ease), min(len(audio), b + ease)
        env = np.full(hi - lo, EMPH_GAIN, dtype=np.float32)
        up, down = a - lo, hi - b
        env[:up] = 1 + (EMPH_GAIN - 1) * (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, up)))
        env[len(env) - down:] = 1 + (EMPH_GAIN - 1) * (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, down)))
        gain[lo:hi] = np.maximum(gain[lo:hi], env)
    audio = audio * gain
    cuts = {}
    for tok, (s, _) in zip(tokens, spans):
        if tok.start_ts is None:
            continue
        if s in beats:
            cuts[int(tok.start_ts * RATE)] = BEAT          # "|": a full beat
        elif any(s == es for es, _ in emph):
            cuts.setdefault(int(tok.start_ts * RATE), BEAT / 2)  # before a pressed word: a half beat
    if not cuts:
        return audio
    pieces, last = [], 0
    for c in sorted(cuts):
        if c > last:
            pieces.append(fade(audio[last:c].copy(), ms=6))
        pieces.append(np.zeros(int(RATE * cuts[c]), dtype=np.float32))
        last = c
    pieces.append(fade(audio[last:].copy(), ms=6))
    return np.concatenate([p for p in pieces if p.size])


def trim(a, level=0.01, keep=0.04):
    """Cut leading and trailing near-silence, keeping a short natural edge."""
    import numpy as np
    loud = np.flatnonzero(np.abs(a) > level)
    if not loud.size:
        return a
    pad = int(RATE * keep)
    return a[max(0, loud[0] - pad): loud[-1] + pad]


def blend(pipe, spec):
    """'am_liam' -> 'am_liam'; 'am_liam:0.7,am_eric:0.3' -> weighted voice tensor."""
    if "," not in spec and ":" not in spec:
        return spec
    pairs = [(p.split(":")[0], float(p.split(":")[1]) if ":" in p else 1.0) for p in spec.split(",")]
    total = sum(w for _, w in pairs)
    return sum(pipe.load_voice(v) * (w / total) for v, w in pairs)


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_timings(path, cues):
    """Line timings as JSON (for scene timing) and, next to it, an .srt (for captions)."""
    import json
    with open(path, "w") as f:
        json.dump(cues, f, indent=1)
    with open(os.path.splitext(path)[0] + ".srt", "w") as f:
        for i, c in enumerate(cues, 1):
            f.write(f"{i}\n{srt_time(c['start'])} --> {srt_time(c['end'])}\n{c['text']}\n\n")


def opt(argv, name, default):
    return argv[argv.index(name) + 1] if name in argv else default


def main(argv):
    if len(argv) < 2 or "--voice" not in argv:
        print(__doc__)
        return 2
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline
    src, out = argv[0], argv[1]
    voice = opt(argv, "--voice", "")
    speed = float(opt(argv, "--speed", 1.0))
    gap = float(opt(argv, "--pause", 0.35))
    tone = opt(argv, "--tone", "")
    lang = opt(argv, "--lang", voice.split(":")[0][0])
    if tone and tone not in TONES:
        print(f"Unknown --tone {tone}; choose from {', '.join(TONES)}")
        return 2
    if lang not in "abh" or len(lang) != 1:
        print(f"Kokoro cannot speak language '{lang}' here. For Telugu, see templates/voice.md.")
        return 2
    pipe = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    style = blend(pipe, voice)
    pause = np.zeros(int(RATE * gap), dtype=np.float32)
    chunks, warned, cues, pos = [], False, [], 0
    for raw in open(src).read().strip().split("\n"):
        if not raw.strip():
            if chunks:
                chunks.append(pause)  # end of a thought: one extra gap
                pos += len(pause)
            continue
        text, emph, beats = parse(raw.strip())
        parts = []
        for r in pipe(text, voice=style, speed=speed):
            audio = r.audio.numpy() if hasattr(r.audio, "numpy") else np.asarray(r.audio)
            tokens = r.tokens or []
            if (emph or beats) and tokens and all(t.start_ts is not None for t in tokens):
                audio = shape(audio, tokens, align(text, tokens), emph, beats)
            elif (emph or beats) and not warned:
                print("Note: emphasis and beats need English word timings; reading those lines plainly.")
                warned = True
            parts.append(audio)
        spoken = trim(np.concatenate(parts))
        cues.append({"start": round(pos / RATE, 3), "end": round((pos + len(spoken)) / RATE, 3), "text": text})
        chunks += [spoken, pause]
        pos += len(spoken) + len(pause)
    audio = np.concatenate(chunks[:-1])
    if tone:
        audio = ffmpeg(audio, TONES[tone])
    sf.write(out, audio, RATE)
    if "--timings" in argv:
        write_timings(opt(argv, "--timings", ""), cues)
    print(f"OK {out} {len(audio) / RATE:.1f}s voice={voice} speed={speed} pause={gap} tone={tone or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
