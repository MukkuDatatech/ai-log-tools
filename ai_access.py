#!/usr/bin/env python3
"""Check whether AI training, search and user-fetch bots can reach a page:
what robots.txt says for each one, and what your server actually returns to its user agent.

Usage: python ai_access.py URL
Standard library only.
"""
import re
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlsplit

BROWSER = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
_WK = "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; {}; +{})"

# (robots.txt token, purpose, user-agent string or None for robots-only tokens, obeys robots.txt?)
# UA strings follow each company's published format; version numbers change over time,
# but firewall rules and robots.txt match on the product token (GPTBot, ClaudeBot, ...).
AGENTS = [
    ("GPTBot", "training", _WK.format("GPTBot/1.3", "https://openai.com/gptbot"), True),
    ("OAI-SearchBot", "search", _WK.format("OAI-SearchBot/1.3", "https://openai.com/searchbot"), True),
    ("ChatGPT-User", "user fetch", _WK.format("ChatGPT-User/1.0", "https://openai.com/bot"), False),
    ("ClaudeBot", "training", _WK.format("ClaudeBot/1.0", "claudebot@anthropic.com"), True),
    ("Claude-SearchBot", "search", _WK.format("Claude-SearchBot/1.0", "https://www.anthropic.com"), True),
    ("Claude-User", "user fetch", _WK.format("Claude-User/1.0", "https://www.anthropic.com"), True),
    ("PerplexityBot", "search", _WK.format("PerplexityBot/1.0", "https://perplexity.ai/perplexitybot"), True),
    ("Perplexity-User", "user fetch", _WK.format("Perplexity-User/1.0", "https://perplexity.ai/perplexity-user"), False),
    ("CCBot", "training", "CCBot/2.0 (https://commoncrawl.org/faq/)", True),
    ("Google-Extended", "training", None, True),
    ("Applebot-Extended", "training", None, True),
]


# ---------- robots.txt (RFC 9309: group by exact token, longest match wins, Allow wins ties) ----------

def parse_robots(text):
    """Return {lowercased agent token: [(allow: bool, path pattern), ...]}."""
    groups, agents, rules_seen = {}, [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if rules_seen:  # a user-agent line after rules starts a new group
                agents, rules_seen = [], False
            agents.append(value.lower())
            groups.setdefault(value.lower(), [])
        elif key in ("allow", "disallow") and agents:
            rules_seen = True
            if value:  # an empty Disallow means "allow everything"
                for a in agents:
                    groups[a].append((key == "allow", value))
    return groups


def _pattern_matches(pattern, path):
    regex = re.escape(pattern).replace(r"\*", ".*")
    if regex.endswith(r"\$"):
        regex = regex[:-2] + "$"
    return re.match(regex, path) is not None


def robots_allows(groups, token, path):
    rules = groups.get(token.lower())
    if rules is None:
        rules = groups.get("*", [])
    best = None  # (length, allow)
    for allow, pattern in rules:
        if _pattern_matches(pattern, path):
            cand = (len(pattern), allow)
            if best is None or cand[0] > best[0] or (cand[0] == best[0] and allow):
                best = cand
    return True if best is None else best[1]


def named_in_robots(groups, token):
    return token.lower() in groups


# ---------- HTTP ----------

def get(url, ua):
    """Return (status, short note). Never raises for HTTP errors."""
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read(200_000).decode("utf-8", "replace")
            return r.status, _note(r.headers, body)
    except urllib.error.HTTPError as exc:
        body = exc.read(200_000).decode("utf-8", "replace") if exc.fp else ""
        return exc.code, _note(exc.headers, body)
    except (urllib.error.URLError, OSError) as exc:
        return None, f"no response ({getattr(exc, 'reason', exc)})"


def _note(headers, body):
    if headers and headers.get("cf-mitigated") == "challenge":
        return "Cloudflare challenge"
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", body)
    if title and re.search(r"(?i)just a moment|attention required|captcha|access denied", title.group(1)):
        return "challenge/CAPTCHA page"
    return ""


def verdict(robots_ok, obeys, status, baseline):
    if status is None:
        return "?"
    if baseline and baseline < 400 and status >= 400:
        return "BLOCKED by server" + ("" if robots_ok else " + robots.txt")
    if not robots_ok:
        return "blocked by robots.txt" if obeys else "robots.txt says no (bot may ignore it)"
    return "ok" if status < 400 else "error"


def main(url):
    parts = urlsplit(url)
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    r_status, r_text = None, ""
    req = urllib.request.Request(urljoin(url, "/robots.txt"), headers={"User-Agent": BROWSER})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            r_status, r_text = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        r_status = exc.code
    except (urllib.error.URLError, OSError):
        pass
    # RFC 9309: 4xx = no restrictions; 5xx or unreachable = assume everything is disallowed.
    groups = parse_robots(r_text) if r_status and r_status < 400 else {}
    robots_unreachable = r_status is None or r_status >= 500
    base_status, base_note = get(url, BROWSER)
    print(f"{url}")
    print(f"robots.txt: HTTP {r_status or 'unreachable'}"
          + ("  (treat as: all crawling disallowed)" if robots_unreachable else ""))
    print(f"browser baseline: HTTP {base_status or '-'} {base_note}".rstrip())
    if base_status is None or base_status >= 400:
        print("  warning: the server blocks this script even with a browser user agent, so the\n"
              "  HTTP column can't single out bot blocks. Run it from another network.")
    print()
    print(f"{'agent':<18}{'purpose':<12}{'robots.txt':<22}{'HTTP':<6}verdict")
    for token, purpose, ua, obeys in AGENTS:
        ok = False if robots_unreachable else robots_allows(groups, token, path)
        rtxt = ("allow" if ok else "DISALLOW") + (" (named)" if named_in_robots(groups, token) else " (via *)")
        if ua is None:
            print(f"{token:<18}{purpose:<12}{rtxt:<22}{'-':<6}robots.txt token only, never fetches")
            continue
        time.sleep(1)  # be polite to your own server
        status, note = get(url, ua)
        v = verdict(ok, obeys, status, base_status)
        print(f"{token:<18}{purpose:<12}{rtxt:<22}{str(status or '-'):<6}{v}{'  ' + note if note else ''}")
    print()
    print("A server block of a spoofed user agent is a strong hint, not proof: some firewalls also\n"
          "check that the request comes from the bot's published IP ranges. Confirm with your logs.")


def cli():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])


if __name__ == "__main__":
    cli()
