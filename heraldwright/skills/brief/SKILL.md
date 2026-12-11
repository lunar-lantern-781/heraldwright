---
name: brief
description: Start Heraldwright for a product. Interviews the owner briefly, builds the fact sheet every claim must come from, sets the brand voice and channels, and creates the .heraldwright/ workspace the marketing agents share. Use when the user says "brief", "start heraldwright", "promote my product", "set up marketing", or when the campaign skill finds no .heraldwright/ folder.
---

# Brief

## 1. Look before asking
Read what already exists so the interview stays short: the README, CHANGELOG, docs, release notes, test
reports, any `launch/` or `marketing/` folder, existing drafts, the repo's icon and screenshots. If the
project uses Squadwright, read `.squadwright/` too (product spec, decisions, test reports).

## 2. Interview (at most 4 questions, AskUserQuestion, each with a recommended default)
- Who is this for, and what should they do after seeing a post? (try it, star it, sign up, buy)
- Which channels, and do the brand accounts exist yet? (default: LinkedIn page, Instagram, YouTube)
- Voice: as a brand ("we" / product name) or a named person? Default: the brand. Heraldwright never
  invents a persona that pretends to be a real individual.
- Anything off limits: topics, competitors not to name, claims not to make, identity details to keep
  private.

## 3. Create the workspace in the project root

```
.heraldwright/
  brand.md          ← from templates/brand.md: audience, positioning, voice, visual identity, rules
  sources.md        ← from templates/sources.md: the fact sheet; every number and claim with its source
  calendar.md       ← from templates/calendar.md: what goes out where and when, and its status
  platform-specs.json ← copied from templates/platform-specs.json (sizes, limits); update if a platform changes
  voice.md          ← only if videos with narration are planned: from templates/voice.md
  posts/            ← one folder per post: copy per channel, assets, check report
  assets/           ← shared images (logo, icon, screenshots, product footage)
  tmp/              ← disposable renders; add to .gitignore
```

Never put account passwords, tokens or personal identity details in these files.

## 4. Fact sheet first
Fill `sources.md` from what you read: each claim as one line with its source (file and line, URL, or
"owner said, <date>"). Anything without a source is marked UNVERIFIED and may not appear in a post until
the owner confirms it.

## 5. Hand over
Summarise the brief in 5 lines, list any UNVERIFIED claims for the owner to confirm, then run the
`campaign` skill.
