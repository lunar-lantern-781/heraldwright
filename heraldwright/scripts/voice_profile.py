#!/usr/bin/env python3
"""Measure a voice's pitch and pace from a short reading, locally, to pick a SIMILAR (never cloned) voice.

Usage (tools environment's Python, ffmpeg installed):
  ~/.heraldwright-tools/venv/bin/python voice_profile.py <recording> --words <word count of the passage>
Prints median pitch (Hz), pitch range, and words per minute. Stores nothing; the caller deletes the recording.
"""
import subprocess
import sys

import numpy as np

RATE = 16000


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def f0_track(x, frame=0.04, hop=0.01, fmin=70, fmax=350):
    n, h = int(frame * RATE), int(hop * RATE)
    lo, hi = int(RATE / fmax), int(RATE / fmin)
    out = []
    for i in range(0, len(x) - n, h):
        seg = x[i:i + n] - x[i:i + n].mean()
        if np.sqrt((seg ** 2).mean()) < 0.02:
            continue
        ac = np.correlate(seg, seg, "full")[n - 1:]
        if ac[0] <= 0:
            continue
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] / ac[0] > 0.45:
            out.append(RATE / lag)
    return np.array(out)


def speech_seconds(x, hop=0.01):
    h = int(hop * RATE)
    frames = [np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, len(x) - h, h)]
    thr = max(0.01, np.percentile(frames, 60) * 0.25)
    voiced = np.array(frames) > thr
    idx = np.where(voiced)[0]
    return (idx[-1] - idx[0]) * hop if len(idx) else 0.0


def main(argv):
    if not argv or "--words" not in argv:
        print(__doc__)
        return 2
    x = load(argv[0])
    words = int(argv[argv.index("--words") + 1])
    f0 = f0_track(x)
    secs = speech_seconds(x)
    if len(f0) < 20 or secs < 5:
        print("ERROR: not enough clear speech; record again closer to the microphone")
        return 1
    med, p10, p90 = np.median(f0), np.percentile(f0, 10), np.percentile(f0, 90)
    wpm = words / secs * 60
    register = "low" if med < 110 else "lower-mid" if med < 140 else "mid" if med < 180 else "higher-mid" if med < 220 else "high"
    pace = "slow" if wpm < 130 else "calm" if wpm < 155 else "brisk" if wpm < 180 else "fast"
    print(f"median_pitch_hz={med:.0f} range_hz={p10:.0f}-{p90:.0f} register={register}")
    print(f"speech_seconds={secs:.1f} words={words} wpm={wpm:.0f} pace={pace}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
