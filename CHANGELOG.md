# Changelog

## 0.2.0 (2026-12-19)
- Narration: `speak.py` with Kokoro (local), weighted voice blends, `--pause`, `--tone light`, phrase-edge
  silence trimming, `*emphasis*` and `|` beats, Hindi voices, `--timings` (JSON + .srt captions).
- Voice matching: `voice_profile.py` measures pitch and pace locally; recordings are deleted after measuring.
- Video: frame-exact rendering in `record_scene.mjs --fps` (no dropped frames), encoded with ffmpeg.
- README: "What this plugin runs, sends and fetches" now covers narration and the one-time model download.

## 0.1.0 (2026-12-11)
- First release: brief and campaign skills; brand strategist, copywriter, visual designer, video producer,
  claims checker and community manager; post linter, exact-size renderer, scene recorder.
