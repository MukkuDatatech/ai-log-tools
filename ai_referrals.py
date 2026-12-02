#!/usr/bin/env python3
"""Count visits that AI assistants send to your site, from an access log.

Usage: python ai_referrals.py access.log [access.log.1 ...]
Reads Apache/Nginx "combined" format. Standard library only.
"""
import re
import sys
from collections import Counter, defaultdict
from urllib.parse import urlsplit, parse_qs

# Referrer host -> assistant. Subdomains match too (www.perplexity.ai).
AI_HOSTS = {
    "chatgpt.com": "ChatGPT",
    "chat.openai.com": "ChatGPT",
    "perplexity.ai": "Perplexity",
    "gemini.google.com": "Gemini",
    "copilot.microsoft.com": "Copilot",
    "claude.ai": "Claude",
    "chat.deepseek.com": "DeepSeek",
    "grok.com": "Grok",
}
# ChatGPT adds utm_source=chatgpt.com to links it shows; this catches visits
# whose referrer was stripped (common from the mobile apps).
AI_UTM = {"chatgpt.com": "ChatGPT"}

LINE = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+) [^"]*" '
    r'(?P<status>\d{3}) \S+ "(?P<ref>[^"]*)" "(?P<ua>[^"]*)"'
)


def assistant_for(ref, path):
    host = (urlsplit(ref).hostname or "") if ref not in ("", "-") else ""
    for known, name in AI_HOSTS.items():
        if host == known or host.endswith("." + known):
            return name
    source = parse_qs(urlsplit(path).query).get("utm_source", [""])[0].lower()
    return AI_UTM.get(source)


def main(files):
    by_ai, pages = Counter(), defaultdict(Counter)
    total = 0
    for name in files:
        with open(name, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = LINE.match(line)
                if not m or m["method"] != "GET" or not m["status"].startswith("2"):
                    continue
                total += 1
                ai = assistant_for(m["ref"], m["path"])
                if ai:
                    by_ai[ai] += 1
                    pages[ai][urlsplit(m["path"]).path] += 1
    found = sum(by_ai.values())
    print(f"{found} of {total} successful page views came from an AI assistant")
    for ai, n in by_ai.most_common():
        top = ", ".join(f"{p} ({c})" for p, c in pages[ai].most_common(3))
        print(f"  {ai:<11}{n:>6}   top pages: {top}")


def cli():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])


if __name__ == "__main__":
    cli()
