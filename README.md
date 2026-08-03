<p align="center">
  <a href="https://ggscore.net"><img src="docs/banner.jpg" alt="GGScore CS2 Telegram Bot — results and schedule via REST API" width="800" /></a>
</p>

<p align="center">
  <a href="https://ggscore.net"><img src="docs/icon.png" alt="GGScore" width="64" height="64" /></a>
</p>

# CS2 Telegram Bot — Results & Schedule via REST API (no scraping)

Minimal **Python** Telegram bot for **Counter-Strike 2** match data via the **[GGScore CS2 Match Data API](https://ggscore.net)**:

- **`/results`** — recent **played** matches (`GET /api/v2/matches`)
- **`/schedule`** — **upcoming** fixtures (`GET /api/v2/upcoming_matches`)

No HTML scraping. Built with [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) + `httpx`.

[![GGScore](https://img.shields.io/badge/API-ggscore.net-orange)](https://ggscore.net)
[![Docs](https://img.shields.io/badge/docs-quickstart-blue)](https://ggscore.net/docs)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Features

- Commands for **scores** and **upcoming CS2 schedule**
- Auth via **`CS2_MATCH_API_KEY`**
- Configurable cache TTL (default **120s**) for Free-tier quotas
- Override host with **`CS2_MATCH_API_BASE`**

## Related

| Resource | Link |
|----------|------|
| Get Free API key | https://ggscore.net |
| API docs | https://ggscore.net/docs |
| CS2 API overview | https://ggscore.net/guides/cs2-match-data-api |
| Discord twin | [discord-cs2-bot](https://github.com/ggscore-org/discord-cs2-bot) |
| Python SDK | [python-client](https://github.com/ggscore-org/python-client) |
| Org | [ggscore-org](https://github.com/ggscore-org) |

## Setup

```bash
git clone https://github.com/ggscore-org/telegram-cs2-bot.git
cd telegram-cs2-bot
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# TELEGRAM_BOT_TOKEN (BotFather) + CS2_MATCH_API_KEY
python bot.py
```

## Environment

| Variable | Required | Default |
|----------|----------|---------|
| `TELEGRAM_BOT_TOKEN` | yes | — |
| `CS2_MATCH_API_KEY` | yes | cabinet `X-API-Key` |
| `CS2_MATCH_API_BASE` | no | `https://api.ggscore.net` |
| `CACHE_TTL_SECONDS` | no | `120` |

## API used

```http
GET /api/v2/matches?page=1&limit=5
GET /api/v2/upcoming_matches?page=1&limit=5
X-API-Key: <your key>
Host: api.ggscore.net
```

## Rate limits

Free tiers are for prototyping. Default cache is **120s**. Increase `CACHE_TTL_SECONDS` or upgrade before production traffic.

## License

MIT — see [LICENSE](LICENSE).
