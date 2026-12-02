#!/usr/bin/env python3
"""Show what a non-JavaScript AI crawler can read on a page, and whether robots.txt lets it in.

Usage: python ai_view.py URL ["phrase that must be visible" ...]
Standard library only.
"""
import html
import re
import sys
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urljoin

# Crawlers that fetch raw HTML and don't execute JavaScript.
AGENTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "PerplexityBot", "CCBot"]
UA = "Mozilla/5.0 (compatible; GPTBot/1.2; +https://openai.com/gptbot)"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def visible_text(page):
    page = re.sub(r"(?is)<(script|style|noscript|template|svg)\b.*?</\1>", " ", page)
    page = re.sub(r"(?s)<!--.*?-->", " ", page)
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    return re.sub(r"\s+", " ", text).strip()


def robots_verdicts(url):
    rp = urllib.robotparser.RobotFileParser(urljoin(url, "/robots.txt"))
    try:
        rp.read()
    except (urllib.error.URLError, OSError):
        return {a: "robots.txt unreachable" for a in AGENTS}
    return {a: "allowed" if rp.can_fetch(a, url) else "BLOCKED" for a in AGENTS}


def main(url, phrases):
    try:
        status, page = fetch(url)
    except urllib.error.HTTPError as exc:
        sys.exit(f"{url} -> HTTP {exc.code}: the crawler would get an error page")
    except (urllib.error.URLError, OSError) as exc:
        sys.exit(f"could not fetch {url}: {getattr(exc, 'reason', exc)}")
    text = visible_text(page)
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
    print(f"{url} -> HTTP {status}, {len(page):,} bytes of HTML, {len(text.split()):,} words readable without JS")
    print(f"title: {html.unescape(title.group(1)).strip() if title else '(none)'}")
    print(f"first words: {text[:160]}")
    for p in phrases:
        print(f"  {'found  ' if p.lower() in text.lower() else 'MISSING'} \"{p}\"")
    print("robots.txt:")
    for agent, verdict in robots_verdicts(url).items():
        print(f"  {agent:<15}{verdict}")


def cli():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # odd characters in page text
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])


if __name__ == "__main__":
    cli()
