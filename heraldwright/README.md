# Heraldwright

An AI marketing team for Claude Code. A Marketing Lead and six specialist agents plan a campaign, write
platform-ready posts, design carousels and banners, script and render short videos, and check every
claim against your own fact sheet. Nothing is posted for you: every post comes to you for approval, and
you publish it.

## Install

```
/plugin marketplace add lunar-lantern-781/heraldwright
/plugin install heraldwright@heraldwright-marketplace
```

Adding the marketplace only makes Heraldwright available; the second command installs it. If
`/heraldwright:brief` is an unknown command, install the plugin, then start a new Claude Code session.

## How to use it

1. In your product's folder, run `/heraldwright:brief`. It reads your README, changelog and docs, asks up
   to four questions (audience, channels, voice, what's off limits) and creates `.heraldwright/` with a
   brand guide, a fact sheet of every claim with its source, a calendar and platform specs.
2. Run `/heraldwright:campaign`. The lead proposes a 1–2 week calendar; you confirm it.
3. For each post, the team produces the copy per channel, images in exact sizes, and video scripts (and
   videos, once the video tools are set up). The post linter and the claims checker must pass.
4. You get each post with its check report and choose: post as is, edit, or drop.
5. After posting, paste comments back and the community manager drafts replies for you to approve.

## The team

| Agent | Job |
|---|---|
| Marketing Lead (`campaign` skill) | Plans, delegates, runs checks, brings every post to you |
| `brand-strategist` | Audience, positioning, voice, content pillars, calendar, profile bios |
| `copywriter` | Platform-native posts, captions, titles and descriptions; only sourced claims |
| `visual-designer` | Carousels, covers, thumbnails, banners, rendered to exact sizes |
| `video-producer` | Scripts, shot lists, animated scenes, narration and captions |
| `claims-checker` | Traces every claim, checks platform rules, privacy and AI disclosure; Pass or Fail |
| `community-manager` | Reply drafts and a feedback summary from comments you paste in |

## Principles

- **Every claim has a source** in `.heraldwright/sources.md`; unsourced claims don't go out.
- **An honest brand:** no fake testimonials, personas, numbers, urgency or engagement bait.
- **Premium over volume:** real product footage and real numbers, restrained design, one idea per post.
- **Your identity stays private** unless you choose otherwise. Narration uses a voice that matches your
  voice profile but is never a clone of you or anyone else.

## What this plugin runs, sends and fetches

- **Files:** agents read your project and write only under `.heraldwright/` (posts, images, videos, notes).
- **Bundled scripts** (in `scripts/`, run locally, no network): `post_lint.py` checks post copy against
  platform limits and banned patterns; `render.py` renders HTML to PNG with your installed Chrome,
  Chromium or Edge; `check_tools.py` reports which content tools are installed; `record_scene.mjs`
  records an HTML animation to video with the Playwright library (real time, or frame by frame with
  `--fps`), if you installed it.
- **Narration and voice** (only if you set up the video tools): `speak.py` narrates a script with the
  Kokoro text-to-speech model on your machine. On first use Kokoro downloads its model files (about
  330 MB) from Hugging Face into `~/.heraldwright-tools/hf-cache`; after that it runs offline. Your script
  text never leaves your machine. `voice_profile.py` measures pitch and pace from a recording you
  provide, locally with `ffmpeg`, so a stock voice can be matched to yours; it never clones a voice, and
  the playbook deletes the recording after measuring.
- **Optional tools you install yourself, after being asked:** the Playwright library and `ffmpeg` for
  video, and Kokoro for narration, into `~/.heraldwright-tools`. Heraldwright never installs anything
  without your yes.
- **Web research:** the brand strategist may use Claude Code's web search and fetch tools to study public
  channels and formats. Your files are not sent anywhere.
- **No posting, no logins, no accounts:** Heraldwright never signs in to or publishes on any platform.
  No telemetry and nothing sent to the plugin author.

## Testing

```bash
python3 -m unittest discover -s heraldwright/tests
```

MIT licensed. Sister plugin of [Squadwright](https://github.com/lunar-lantern-781/squadwright).
