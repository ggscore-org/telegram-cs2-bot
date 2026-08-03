# Telegram CS2 match bot (GGScore API)

Minimal [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) bot:

- `/results` — recent **played** matches (`GET /api/v2/matches`)
- `/schedule` — **upcoming** fixtures (`GET /api/v2/upcoming_matches`)

No HTML scraping. Cache responses locally (default 120s) so Free-tier quotas last.

- Docs: https://ggscore.net/docs  
- Get a key: https://ggscore.net  

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# TELEGRAM_BOT_TOKEN + CS2_MATCH_API_KEY
python bot.py
```

## Env

| Variable | Required | Default |
|----------|----------|---------|
| `TELEGRAM_BOT_TOKEN` | yes | — (BotFather) |
| `CS2_MATCH_API_KEY` | yes | — |
| `CS2_MATCH_API_BASE` | no | `https://api.ggscore.net` |
| `CACHE_TTL_SECONDS` | no | `120` |

## License

MIT
