#!/usr/bin/env python3
"""Check whether log hits that claim to be AI crawlers come from the crawler's real IP ranges.

Usage: python verify_ai_bots.py access.log [access.log.1 ...]
Reads Apache/Nginx "combined" format. Standard library only; fetches the
published IP range files once per run.
"""
import ipaddress
import json
import re
import sys
import urllib.request

# Crawlers whose operators publish IP ranges (same JSON shape for all).
RANGES = {
    "GPTBot": "https://openai.com/gptbot.json",
    "OAI-SearchBot": "https://openai.com/searchbot.json",
    "ChatGPT-User": "https://openai.com/chatgpt-user.json",
    "PerplexityBot": "https://www.perplexity.ai/perplexitybot.json",
    "Perplexity-User": "https://www.perplexity.ai/perplexity-user.json",
}

# Combined log format: IP is the first field, user agent is the last quoted field.
LINE = re.compile(r'^(\S+) .*"([^"]*)"$')


def load(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ai-log-tools"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.load(r)
    return [ipaddress.ip_network(p.get("ipv4Prefix") or p.get("ipv6Prefix"))
            for p in data["prefixes"]]


def classify(lines, nets):
    counts = {}
    for line in lines:
        m = LINE.match(line.strip())
        if not m:
            continue
        ip, ua = m.groups()
        for bot, ranges in nets.items():
            if bot.lower() not in ua.lower():
                continue
            try:
                addr = ipaddress.ip_address(ip)
                status = "verified" if any(addr in n for n in ranges) else "FAKE"
            except ValueError:
                status = "bad-ip"
            counts[(bot, status)] = counts.get((bot, status), 0) + 1
    return counts


def main(files):
    nets = {}
    for bot, url in RANGES.items():
        try:
            nets[bot] = load(url)
        except Exception as exc:  # one unreachable list shouldn't stop the run
            print(f"warning: could not load {bot} ranges ({exc}); skipping", file=sys.stderr)
    lines = (l for f in files for l in open(f, encoding="utf-8", errors="replace"))
    for (bot, status), n in sorted(classify(lines, nets).items()):
        print(f"{bot:16} {status:9} {n}")


def cli():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])


if __name__ == "__main__":
    cli()
