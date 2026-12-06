<p align="center">
  <a href="https://ggscore.net"><img src="docs/banner.jpg" alt="GGScore CS2 Telegram Bot — results and schedule via REST API" width="800" /></a>
</p>

# CS2 Telegram Bot — Results and Schedule via REST API

Runnable **Python** starter for Counter-Strike 2 match data using [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) and the [GGScore CS2 Match Data API](https://ggscore.net). No HTML scraping or browser automation.

- Website and free key: [ggscore.net](https://ggscore.net/developers?utm_source=github&utm_medium=referral&utm_campaign=telegram_bot&utm_content=readme)
- API documentation: [ggscore.net/docs](https://ggscore.net/docs?utm_source=github&utm_medium=referral&utm_campaign=telegram_bot&utm_content=readme)
- Match-data guide: https://ggscore.net/guides/cs2-match-data-api
- Discord starter: https://github.com/ggscore-org/discord-cs2-bot
- JavaScript and Python SDKs: [Developers hub](https://ggscore.net/developers?utm_source=github&utm_medium=referral&utm_campaign=telegram_bot&utm_content=readme)

## Commands and features

- **`/results`** — recent played matches from `GET /api/v2/matches`.
- **`/schedule`** — upcoming fixtures from `GET /api/v2/upcoming_matches`.
- Environment-based Telegram token and `X-API-Key` authentication.
- Per-URL memory cache with configurable TTL (default **120 seconds**).
- Bounded retries for network errors and HTTP `408`, `500`, `502`, `503`, and `504`.
- Last-known-good cached response during temporary API outages, with an explicit chat notice.
- No automatic retry for `401` or daily `429`; quota errors include parsed `Retry-After` guidance.
- Python 3.10/3.12 CI, realistic fixture tests, Ruff checks, and a production Dockerfile.

## Example output

```text
Recent CS2 results:
• Natus Vincere 2:1 FaZe Clan — IEM Cologne · 2026-12-05
• G2 Esports 2:0 Team Spirit — BLAST Premier · 2026-12-04
```

```text
Upcoming CS2 fixtures:
• 2026-12-07 18:30 — Natus Vincere vs FaZe Clan — IEM Cologne
```

These are illustrative fixture messages; the bot renders live data returned by your API key. A temporary outage adds **Showing cached data while GGScore recovers from a temporary API failure.** when stale-cache fallback is used.

## Clean-clone setup

Requirements: Python 3.10+, a Telegram bot created through BotFather, and a GGScore key.

```bash
git clone https://github.com/ggscore-org/telegram-cs2-bot.git
cd telegram-cs2-bot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

On Windows, activate with `.venv\Scripts\activate`. Fill `.env` with `TELEGRAM_BOT_TOKEN` and `CS2_MATCH_API_KEY`; never commit this file or print its values. Start polling:

```bash
python bot.py
```

Open the bot in Telegram and send `/results` or `/schedule`. Optionally configure BotFather's `/setcommands` menu with `results - Recent CS2 results` and `schedule - Upcoming CS2 fixtures`.

## Environment

| Variable | Required | Default |
|----------|----------|---------|
| `TELEGRAM_BOT_TOKEN` | yes | — |
| `CS2_MATCH_API_KEY` | yes | — |
| `CS2_MATCH_API_BASE` | no | `https://api.ggscore.net` |
| `CACHE_TTL_SECONDS` | no | `120` |

Successful API requests consume account quota; fresh cache hits do not. Cache entries are per complete URL, held in memory, and reset when the process restarts. Increase the TTL for production and do not run polling loops against the Free tier. Telegram polling fetches bot updates; it does not poll GGScore until a user invokes a command.

## Docker deployment

```bash
docker build -t ggscore-telegram-bot .
docker run -d --name ggscore-telegram --restart unless-stopped --env-file .env ggscore-telegram-bot
```

Run the container on any always-on Docker host. Use one polling replica per Telegram token; multiple replicas compete for the same updates. Logs never need to contain the API key or Telegram token.

## Verification

```bash
pip install -r requirements-dev.txt
ruff check .
python -m compileall -q bot.py ggscore_client.py
python -m unittest discover -s tests -v
```

Tests use realistic local fixtures and mocked HTTP responses, so they consume no API quota and require no credentials.

## License

MIT — see [LICENSE](LICENSE).
