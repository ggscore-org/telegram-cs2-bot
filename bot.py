#!/usr/bin/env python3
"""Minimal Telegram bot for CS2 matches via GGScore REST API."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

load_dotenv()

API_BASE = os.environ.get("CS2_MATCH_API_BASE", "https://api.ggscore.net").rstrip("/")
API_KEY = os.environ.get("CS2_MATCH_API_KEY", "")
CACHE_TTL = int(os.environ.get("CACHE_TTL_SECONDS", "120"))

_cache: dict[str, tuple[float, Any]] = {}


def _team_title(team: Any) -> str:
    if team is None:
        return "?"
    if isinstance(team, str):
        return team
    if isinstance(team, dict):
        return str(team.get("title") or team.get("name") or "?")
    return str(team)


async def _get_json(path: str, params: dict[str, Any]) -> Any:
    if not API_KEY:
        raise RuntimeError("CS2_MATCH_API_KEY is not set")
    key = f"{path}:{sorted(params.items())}"
    now = time.time()
    hit = _cache.get(key)
    if hit and now - hit[0] < CACHE_TTL:
        return hit[1]

    url = f"{API_BASE}{path}"
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(url, params=params, headers={"X-API-Key": API_KEY})
    if r.status_code == 401:
        raise RuntimeError("API 401 — check CS2_MATCH_API_KEY")
    if r.status_code == 429:
        raise RuntimeError("API 429 — rate limited; wait or lengthen CACHE_TTL_SECONDS")
    r.raise_for_status()
    body = r.json()
    _cache[key] = (now, body)
    return body


def format_played(body: Any) -> str:
    rows = body.get("data") if isinstance(body, dict) else None
    if not rows:
        return "No matches returned."
    lines = ["Recent CS2 results:"]
    for m in rows[:5]:
        won = _team_title(m.get("team_won"))
        lose = _team_title(m.get("team_lose"))
        sw = m.get("score_won", "?")
        sl = m.get("score_lose", "?")
        event = (m.get("event") or {}).get("title") or ""
        when = (m.get("played_at") or "")[:10]
        extra = " · ".join(x for x in (event, when) if x)
        lines.append(f"• {won} {sw}:{sl} {lose}" + (f" — {extra}" if extra else ""))
    return "\n".join(lines)


def format_upcoming(body: Any) -> str:
    rows = body.get("data") if isinstance(body, dict) else None
    if not rows:
        return "No upcoming matches returned."
    lines = ["Upcoming CS2 fixtures:"]
    for m in rows[:5]:
        t1 = _team_title(m.get("team1"))
        t2 = _team_title(m.get("team2"))
        when = (m.get("play_at") or "")[:16].replace("T", " ")
        event = (m.get("event") or {}).get("title") if isinstance(m.get("event"), dict) else ""
        bits = [b for b in (when, f"{t1} vs {t2}", event) if b]
        lines.append("• " + " — ".join(bits))
    return "\n".join(lines)


async def results_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        body = await _get_json("/api/v2/matches", {"page": 1, "limit": 5})
        text = format_played(body)
    except Exception as e:  # noqa: BLE001 — surface to chat
        text = f"Could not fetch results: {e}"
    if update.message:
        await update.message.reply_text(text)


async def schedule_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        body = await _get_json("/api/v2/upcoming_matches", {"page": 1, "limit": 5})
        text = format_upcoming(body)
    except Exception as e:  # noqa: BLE001
        text = f"Could not fetch schedule: {e}"
    if update.message:
        await update.message.reply_text(text)


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is required")
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("results", results_cmd))
    app.add_handler(CommandHandler("schedule", schedule_cmd))
    print("Bot running (commands: /results /schedule)")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
