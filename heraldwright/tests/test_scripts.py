"""Unit tests for Heraldwright scripts. Run: python3 -m unittest discover -s heraldwright/tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINT = os.path.join(ROOT, "scripts", "post_lint.py")
RENDER = os.path.join(ROOT, "scripts", "render.py")
SPECS = os.path.join(ROOT, "templates", "platform-specs.json")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from render import find_browser  # noqa: E402
from speak import parse  # noqa: E402

SOURCES = """| id | Claim | Source | Status |
|---|---|---|---|
| s1 | 22 unit tests | README | VERIFIED |
| s2 | 6 evals | README | VERIFIED |
"""


def run(args):
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True)
    return r.returncode, r.stdout


class LintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.copy = os.path.join(self.tmp.name, "copy.md")
        self.src = os.path.join(self.tmp.name, "sources.md")
        with open(self.src, "w") as f:
            f.write(SOURCES)

    def tearDown(self):
        self.tmp.cleanup()

    def lint(self, text, sources=True):
        with open(self.copy, "w") as f:
            f.write(text)
        args = [LINT, self.copy, "--specs", SPECS] + (["--sources", self.src] if sources else [])
        return run(args)

    def test_clean_post_passes(self):
        code, out = self.lint("## linkedin\nWe ship with 22 unit tests [src: s1] and 6 evals [src: s2].\n")
        self.assertEqual(code, 0, out)

    def test_over_length_fails(self):
        code, out = self.lint("## x\n" + "a" * 281 + "\n", sources=False)
        self.assertEqual(code, 1, out)
        self.assertIn("281 characters", out)

    def test_markers_not_counted_in_length(self):
        body = "a" * 270 + " [src: s1]"
        code, out = self.lint(f"## x\n{body}\n")
        self.assertEqual(code, 0, out)

    def test_emoji_on_linkedin_fails(self):
        code, out = self.lint("## linkedin\nShipped today 🚀\n", sources=False)
        self.assertEqual(code, 1, out)
        self.assertIn("emoji", out)

    def test_too_many_hashtags(self):
        code, out = self.lint("## instagram\nNew release #a #b #c #d #e #f\n", sources=False)
        self.assertEqual(code, 1, out)
        self.assertIn("hashtags", out)

    def test_fake_urgency_and_bait_fail(self):
        code, out = self.lint("## instagram\nLimited time! Comment YES below to get the link.\n", sources=False)
        self.assertEqual(code, 1, out)
        self.assertIn("fake urgency", out)
        self.assertIn("engagement bait", out)

    def test_hype_is_a_warning(self):
        code, out = self.lint("## linkedin\nA game-changer for teams.\n", sources=False)
        self.assertEqual(code, 0, out)
        self.assertIn("hype phrase", out)

    def test_unknown_source_fails(self):
        code, out = self.lint("## linkedin\nWe have 1000 users [src: s9].\n")
        self.assertEqual(code, 1, out)
        self.assertIn("'s9' is not in sources.md", out)

    def test_unverified_marker_fails(self):
        code, out = self.lint("## linkedin\nIt is the fastest tool. UNVERIFIED\n", sources=False)
        self.assertEqual(code, 1, out)

    def test_numbers_without_source_warn(self):
        code, out = self.lint("## linkedin\nIt runs 3 checks.\n")
        self.assertEqual(code, 0, out)
        self.assertIn("no [src: id]", out)

    def test_no_sections_is_bad_input(self):
        code, _ = self.lint("just text\n", sources=False)
        self.assertEqual(code, 2)


@unittest.skipUnless(find_browser(), "no Chrome/Chromium/Edge installed")
class RenderTests(unittest.TestCase):
    def test_renders_exact_size(self):
        with tempfile.TemporaryDirectory() as d:
            html = os.path.join(d, "a.html")
            with open(html, "w") as f:
                f.write("<html><body style='margin:0;background:#1C2736;color:#fff'><h1>Hi</h1></body></html>")
            code, out = run([RENDER, html, os.path.join(d, "a.png"), "--size", "1080x1350"])
            self.assertEqual(code, 0, out)
            self.assertIn("1080x1350", out)

class SpeakMarkupTest(unittest.TestCase):
    def test_emphasis_and_beats(self):
        text, emph, beats = parse("It *refuses* to | close a sprint.")
        self.assertEqual(text, "It refuses to close a sprint.")
        self.assertEqual([text[a:b] for a, b in emph], ["refuses"])
        self.assertEqual([text[a:] for a in beats], ["close a sprint."])

    def test_plain_line_unchanged(self):
        self.assertEqual(parse("You stay in charge."), ("You stay in charge.", [], []))


if __name__ == "__main__":
    unittest.main()
