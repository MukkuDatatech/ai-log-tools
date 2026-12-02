"""Offline tests: python -m unittest discover tests"""
import ipaddress
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ai_referrals  # noqa: E402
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


if __name__ == "__main__":
    unittest.main()
