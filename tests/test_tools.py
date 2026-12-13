"""Offline tests: python -m unittest discover tests"""
import ipaddress
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ai_access  # noqa: E402
import ai_referrals  # noqa: E402
import ai_view  # noqa: E402
import verify_ai_bots  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


class Referrals(unittest.TestCase):
    def test_hosts_and_utm(self):
        f = ai_referrals.assistant_for
        self.assertEqual(f("https://chatgpt.com/", "/"), "ChatGPT")
        self.assertEqual(f("https://www.perplexity.ai/search", "/"), "Perplexity")
        self.assertEqual(f("-", "/p?utm_source=chatgpt.com"), "ChatGPT")
        self.assertIsNone(f("https://notchatgpt.com/", "/"))
        self.assertIsNone(f("https://www.google.com/", "/"))


class Bots(unittest.TestCase):
    def test_classify(self):
        nets = {"GPTBot": [ipaddress.ip_network("132.196.86.0/24")],
                "PerplexityBot": [ipaddress.ip_network("192.0.2.0/24")]}
        with open(os.path.join(HERE, "bots.log"), encoding="utf-8") as fh:
            counts = verify_ai_bots.classify(fh, nets)
        self.assertEqual(counts, {("GPTBot", "verified"): 1, ("GPTBot", "FAKE"): 1,
                                  ("PerplexityBot", "bad-ip"): 1})


SPA = """<html><head><title>Acme</title><script>window.__DATA__={"price":"$49"}</script>
<style>body{color:red}</style></head><body><div id="root"></div><noscript>Enable JavaScript</noscript>
<script src="/app.js"></script></body></html>"""

SSR = """<html><head><title>Acme &amp; Co</title></head><body><h1>Pricing</h1>
<!-- hidden note --><p>Plans start at $49 a month.</p></body></html>"""


class AiView(unittest.TestCase):
    def test_spa_has_no_readable_text(self):
        self.assertEqual(ai_view.visible_text(SPA), "Acme")

    def test_server_rendered_text_is_readable(self):
        text = ai_view.visible_text(SSR)
        self.assertIn("Plans start at $49 a month.", text)
        self.assertIn("Acme & Co", text)
        self.assertNotIn("hidden note", text)


class AiAccess(unittest.TestCase):
    ROBOTS = """
User-agent: GPTBot
User-agent: CCBot
Disallow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: *
Disallow: /private/
Allow: /private/public-*.html$
Disallow: /*?session=
"""

    def test_groups_and_precedence(self):
        g = ai_access.parse_robots(self.ROBOTS)
        allows = ai_access.robots_allows
        self.assertFalse(allows(g, "GPTBot", "/pricing"))
        self.assertFalse(allows(g, "ccbot", "/"))
        self.assertTrue(allows(g, "OAI-SearchBot", "/private/x"))  # own group, * ignored
        self.assertTrue(allows(g, "ClaudeBot", "/pricing"))  # falls back to *
        self.assertFalse(allows(g, "ClaudeBot", "/private/x"))
        self.assertTrue(allows(g, "ClaudeBot", "/private/public-a.html"))  # longer Allow wins
        self.assertFalse(allows(g, "ClaudeBot", "/private/public-a.html?x"))  # $ anchors
        self.assertFalse(allows(g, "ClaudeBot", "/a?session=1"))
        self.assertTrue(ai_access.named_in_robots(g, "gptbot"))
        self.assertFalse(ai_access.named_in_robots(g, "ClaudeBot"))

    def test_empty_disallow_and_no_robots(self):
        g = ai_access.parse_robots("User-agent: *\nDisallow:\n")
        self.assertTrue(ai_access.robots_allows(g, "GPTBot", "/"))
        self.assertTrue(ai_access.robots_allows({}, "GPTBot", "/"))

    def test_verdict(self):
        v = ai_access.verdict
        self.assertEqual(v(True, True, 403, 200), "BLOCKED by server")
        self.assertEqual(v(False, True, 403, 200), "BLOCKED by server + robots.txt")
        self.assertEqual(v(False, True, 200, 200), "blocked by robots.txt")
        self.assertIn("may ignore", v(False, False, 200, 200))
        self.assertEqual(v(True, True, 200, 200), "ok")
        self.assertEqual(v(True, True, 403, 403), "error")


if __name__ == "__main__":
    unittest.main()
