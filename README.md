# ai-log-tools

Small, dependency-free Python scripts for checking how AI crawlers and assistants see your site. Two of them answer questions from your web server's access logs:

1. **Are the AI crawlers in my logs real?** `verify_ai_bots.py` checks hits claiming to be GPTBot, OAI-SearchBot, ChatGPT-User, PerplexityBot or Perplexity-User against the IP ranges those companies publish, and flags fakes.
2. **How many visitors do AI assistants send me?** `ai_referrals.py` counts visits referred by ChatGPT, Perplexity, Gemini, Copilot, Claude, DeepSeek and Grok, with the top landing pages for each.

3. **What can an AI crawler actually read on my page?** `ai_view.py` fetches a page like GPTBot does (no JavaScript), shows the readable text and word count, checks phrases you name, and reports what `robots.txt` says for GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, PerplexityBot and CCBot.
4. **Can the AI bots get in at all?** `ai_access.py` checks 11 AI training, search and user-fetch agents against your `robots.txt` (RFC 9309 matching), then requests the page with each bot's user agent and flags anything your server or firewall blocks that a browser gets.

Python 3.8+, standard library only. Works with the Apache/Nginx "combined" log format.

## Install

```bash
pip install git+https://github.com/MukkuDatatech/ai-log-tools
```

This adds four commands: `verify-ai-bots`, `ai-referrals`, `ai-view` and `ai-access`. Or just download the scripts: they have no dependencies.

## Usage

```bash
verify-ai-bots /var/log/nginx/access.log
ai-referrals /var/log/nginx/access.log /var/log/nginx/access.log.1
ai-view https://yoursite.com/pricing "per month"
ai-access https://yoursite.com/pricing
```

Without installing:

```bash
python verify_ai_bots.py /var/log/nginx/access.log
python ai_referrals.py /var/log/nginx/access.log /var/log/nginx/access.log.1
```

Example output:

```text
$ python verify_ai_bots.py access.log
GPTBot           FAKE      1
GPTBot           verified  1
PerplexityBot    bad-ip    1

$ python ai_referrals.py access.log
6 of 8 successful page views came from an AI assistant
  ChatGPT         3   top pages: /pricing (2), /blog/llms-txt (1)
  Perplexity      1   top pages: /blog/llms-txt (1)
  Gemini          1   top pages: / (1)
  Claude          1   top pages: /pricing (1)
```

## How it works

**Crawler verification.** A user-agent string is just text, so anyone can claim to be GPTBot. The script downloads the published range files once per run and checks each claiming hit's IP:

| Crawler | IP ranges |
|---|---|
| GPTBot | https://openai.com/gptbot.json |
| OAI-SearchBot | https://openai.com/searchbot.json |
| ChatGPT-User | https://openai.com/chatgpt-user.json |
| PerplexityBot | https://www.perplexity.ai/perplexitybot.json |
| Perplexity-User | https://www.perplexity.ai/perplexity-user.json |

If one list can't be fetched, that crawler is skipped with a warning rather than reported as fake.

**AI referrals.** A visit counts when its `Referer` host is an assistant's domain (exact or subdomain, so look-alikes such as `notchatgpt.com` don't match), or when the URL carries `utm_source=chatgpt.com`, which ChatGPT adds to its links. Only successful `GET` requests are counted.

**What a crawler can read.** Most AI crawlers fetch raw HTML and don't execute JavaScript (Vercel measured this across GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot and PerplexityBot; Gemini is the exception because it uses Googlebot). `ai_view.py` strips scripts, styles, `<noscript>` and comments and shows what's left. If the word count is near zero, your content is rendered client-side.

## Limits

- Referral counts are a floor: apps and strict `Referrer-Policy` settings drop the referrer, and clicks from Google AI Overviews / AI Mode arrive as plain `google.com`.
- Crawlers that don't publish IP ranges (for example ClaudeBot) aren't verified by this script; use reverse + forward DNS for those.
- Range URLs and referrer domains change over time. PRs welcome.

## Tests

```bash
python -m unittest discover -s tests
```

The tests run offline.

## Background

Write-ups with more detail: [spotting fake AI crawlers](https://dev.to/getvizibleonline/is-that-really-gptbot-how-to-spot-fake-ai-crawlers-in-your-server-logs-9j), [counting AI referral traffic](https://dev.to/getvizibleonline/how-many-visitors-do-chatgpt-and-perplexity-actually-send-you-count-them-from-your-access-logs-3hmb), [what non-JavaScript AI crawlers can read](https://dev.to/getvizibleonline/can-chatgpt-actually-read-your-page-most-ai-crawlers-dont-run-javascript-test-yours-in-one-2gfd) and [which AI bots your robots.txt and firewall let in](https://dev.to/getvizibleonline/your-robotstxt-says-yes-your-firewall-says-403-check-which-ai-bots-can-actually-reach-your-site-n2e).

Made by the team behind [Get AI Vizible](https://getvizible.online), which tracks how AI assistants mention brands. These scripts are free and stand alone; they don't need or call our product.

## License

MIT
