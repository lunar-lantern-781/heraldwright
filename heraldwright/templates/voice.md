# Voice profile for narration

Goal: a voice that feels like the owner's (same broad character) but is not a copy of it.
Heraldwright never clones or trains on recordings of the owner or anyone else.

| Trait | Owner's voice | Notes |
|---|---|---|
| Register / pitch | e.g. lower-mid | |
| Pace | e.g. calm, ~150 words/min | |
| Warmth / energy | e.g. warm, low-key | |
| Accent | e.g. Indian English, neutral US | |
| Style | e.g. explains like a senior engineer to a colleague | |

## Kokoro English voices (local, Apache 2.0)
- American (`--lang a`): af_heart, af_bella, af_nicole, af_sarah, am_michael, am_adam, am_eric, am_liam, am_onyx, am_echo, am_fenrir, am_puck
- British (`--lang b`): bf_emma, bf_isabella, bm_george, bm_lewis, bm_daniel, bm_fable
Match by register (lower voices: am_onyx, am_michael, bm_george; brighter: am_puck, am_eric), then tune `--speed`
(0.85–1.15) to the measured pace. Generate the same short line with 2–3 candidates and let the owner pick by ear.

## Measuring the owner's profile
`~/.heraldwright-tools/venv/bin/python ${CLAUDE_PLUGIN_ROOT}/scripts/voice_profile.py <recording> --words <n>`
reports median pitch, range and words per minute. Delete the recording afterwards; keep only the numbers.

## Chosen engine and voice
- Engine: <installed TTS engine>
- Voice: <voice id>, settings: <speed, pitch>
- Why it matches the profile:
- Alternative: the owner records the narration themselves for a given video.

## Disclosure
If the voice is realistic and synthetic, mark the video as containing altered or synthetic content where the platform asks (YouTube).
