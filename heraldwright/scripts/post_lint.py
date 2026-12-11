#!/usr/bin/env python3
"""Heraldwright post linter: deterministic checks on a post's copy before the claims checker sees it.

copy.md has one section per channel:  ## linkedin, ## instagram, ## youtube-title, ## x, ...
Checks per section: length and emoji/hashtag limits from platform-specs.json, hype phrases, fake urgency,
engagement bait, unresolved markers (TODO, UNVERIFIED, [src: ?]), and that claims carry [src: id] markers
that exist in sources.md (when --sources is given).

Usage: python3 post_lint.py <copy.md> --specs <platform-specs.json> [--sources <sources.md>]
Exit: 0 = clean (warnings allowed), 1 = errors, 2 = bad input.
"""
import json
import re
import sys

SRC_MARKER = re.compile(r"\s*\[src:\s*([^\]]*)\]")
HASHTAG = re.compile(r"(?<![\w#])#[A-Za-z][\w]*")
EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\U00002B50\U00002B55\U0000203C\U00002049\U000023E9-\U000023FA]"
)

HYPE = [
    r"game[- ]chang", r"revolutioni[sz]e", r"\bunlock\b", r"in today'?s fast[- ]paced", r"here'?s the thing",
    r"supercharge", r"\bseamless(ly)?\b", r"next[- ]level", r"\bcutting[- ]edge\b", r"\bleverage\b",
    r"\bsynerg", r"mind[- ]blow", r"you won'?t believe", r"\bdelve\b", r"\belevate\b", r"\bempower",
]
URGENCY = [r"only \d+ (left|spots?)", r"limited time", r"\bact now\b", r"last chance", r"before it'?s too late", r"ends (tonight|today)"]
BAIT = [r"comment ['\"]?\w+['\"]? (below|to get)", r"tag (a|3|three) friends?", r"like (and|&) share", r"smash (the|that) like", r"type ['\"]?(yes|1)['\"]? (below|if)"]
UNRESOLVED = [r"\bTODO\b", r"\bTBD\b", r"UNVERIFIED", r"\[src:\s*\?\s*\]", r"<[a-z ]+>"]


def sections(text):
    out, name, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^##\s+([a-z0-9-]+)\s*$", line.strip().lower())
        if m:
            if name:
                out[name] = "\n".join(buf).strip()
            name, buf = m.group(1), []
        elif name:
            buf.append(line)
    if name:
        out[name] = "\n".join(buf).strip()
    return out


def source_ids(path):
    ids = set()
    with open(path) as f:
        for line in f:
            m = re.match(r"^\|\s*([A-Za-z0-9_-]+)\s*\|", line)
            if m and m.group(1).lower() not in ("id", "---"):
                ids.add(m.group(1))
    return ids


def main(argv):
    if not argv or "--specs" not in argv:
        print(__doc__)
        return 2
    copy_path = argv[0]
    specs = json.load(open(argv[argv.index("--specs") + 1]))
    ids = source_ids(argv[argv.index("--sources") + 1]) if "--sources" in argv else None
    try:
        secs = sections(open(copy_path).read())
    except OSError as e:
        print(f"ERROR: {e}")
        return 2
    if not secs:
        print("ERROR: no '## <channel>' sections found")
        return 2

    errors, warnings = [], []
    for ch, raw in secs.items():
        spec = specs.get(ch)
        clean = SRC_MARKER.sub("", raw)
        low = clean.lower()
        if spec is None:
            warnings.append(f"[{ch}] no limits in platform-specs.json for this section")
            spec = {}
        n = len(clean)
        mx = spec.get("text_max") or spec.get("title_max")
        if mx and n > mx:
            errors.append(f"[{ch}] {n} characters (max {mx})")
        rec = spec.get("text_recommended")
        if rec and n > rec:
            warnings.append(f"[{ch}] {n} characters (recommended up to {rec})")
        em = len(EMOJI.findall(clean))
        if "emoji_max" in spec and em > spec["emoji_max"]:
            errors.append(f"[{ch}] {em} emoji (max {spec['emoji_max']})")
        tags = HASHTAG.findall(clean)
        if "hashtags_max" in spec and len(tags) > spec["hashtags_max"]:
            errors.append(f"[{ch}] {len(tags)} hashtags (max {spec['hashtags_max']})")
        for group, label, bucket in ((HYPE, "hype phrase", warnings), (URGENCY, "fake urgency", errors),
                                     (BAIT, "engagement bait", errors), (UNRESOLVED, "unresolved marker", errors)):
            for pat in group:
                m = re.search(pat, clean if label == "unresolved marker" else low, re.I if label != "unresolved marker" else 0)
                if m:
                    bucket.append(f"[{ch}] {label}: \"{m.group(0)}\"")
        if ids is not None:
            for ref in SRC_MARKER.findall(raw):
                for one in re.split(r"[,\s]+", ref.strip()):
                    if one and one not in ids:
                        errors.append(f"[{ch}] source '{one}' is not in sources.md")
            if re.search(r"\d", clean) and not SRC_MARKER.search(raw) and ch not in ("alt-text",):
                warnings.append(f"[{ch}] contains numbers but no [src: id] markers")

    print(f"Post lint: {len(secs)} section(s), {len(errors)} error(s), {len(warnings)} warning(s)")
    for e in errors:
        print(f"  ERROR  {e}")
    for w in warnings:
        print(f"  WARN   {w}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
