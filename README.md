# ai-log-tools

Two small, dependency-free Python scripts that answer two questions from your web server's access logs:

1. **Are the AI crawlers in my logs real?** `verify_ai_bots.py` checks hits claiming to be GPTBot, OAI-SearchBot, ChatGPT-User, PerplexityBot or Perplexity-User against the IP ranges those companies publish, and flags fakes.
2. **How many visitors do AI assistants send me?** `ai_referrals.py` counts visits referred by ChatGPT, Perplexity, Gemini, Copilot, Claude, DeepSeek and Grok, with the top landing pages for each.

Python 3.8+, standard library only. Works with the Apache/Nginx "combined" log format.

## Install

```bash
pip install ai-log-tools
```

This adds two commands, `verify-ai-bots` and `ai-referrals`. Or just download the two scripts: they have no dependencies.

## Usage

```bash
verify-ai-bots /var/log/nginx/access.log
ai-referrals /var/log/nginx/access.log /var/log/nginx/access.log.1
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

Write-ups with more detail: [spotting fake AI crawlers](https://dev.to/getvizibleonline/is-that-really-gptbot-how-to-spot-fake-ai-crawlers-in-your-server-logs-9j) and [counting AI referral traffic](https://dev.to/getvizibleonline/how-many-visitors-do-chatgpt-and-perplexity-actually-send-you-count-them-from-your-access-logs-3hmb).

Made by the team behind [Get AI Vizible](https://getvizible.online), which tracks how AI assistants mention brands. These scripts are free and stand alone; they don't need or call our product.

## License

MIT
