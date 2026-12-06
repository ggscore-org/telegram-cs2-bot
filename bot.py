"""Telegram bot for CS2 matches via the GGScore REST API."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from ggscore_client import APIResponse, GGScoreClient

load_dotenv()

_client = GGScoreClient(
    api_key=os.environ.get("CS2_MATCH_API_KEY", ""),
    base_url=os.environ.get("CS2_MATCH_API_BASE", "https://api.ggscore.net"),
    cache_ttl=float(os.environ.get("CACHE_TTL_SECONDS", "120")),
)


def _team_title(team: Any) -> str:
    if team is None:
        return "?"
    if isinstance(team, str):
        return team
    if isinstance(team, dict):
        return str(team.get("title") or team.get("name") or "?")
    return str(team)


async def _get_json(path: str, params: dict[str, Any]) -> APIResponse:
    return await _client.get(path, params)


def format_played(body: Any) -> str:
    rows = body.get("data") if isinstance(body, dict) else None
    if not rows:
        return "No matches returned."
    lines = ["Recent CS2 results:"]
    for match in rows[:5]:
        won = _team_title(match.get("team_won"))
        lose = _team_title(match.get("team_lose"))
        score_won = match.get("score_won", "?")
        score_lose = match.get("score_lose", "?")
        event = (match.get("event") or {}).get("title") or ""
        when = (match.get("played_at") or "")[:10]
        extra = " · ".join(value for value in (event, when) if value)
        lines.append(f"• {won} {score_won}:{score_lose} {lose}" + (f" — {extra}" if extra else ""))
    return "\n".join(lines)


def format_upcoming(body: Any) -> str:
    rows = body.get("data") if isinstance(body, dict) else None
    if not rows:
        return "No upcoming matches returned."
    lines = ["Upcoming CS2 fixtures:"]
    for match in rows[:5]:
        team1 = _team_title(match.get("team1"))
        team2 = _team_title(match.get("team2"))
        when = (match.get("play_at") or "")[:16].replace("T", " ")
        event = (match.get("event") or {}).get("title") if isinstance(match.get("event"), dict) else ""
        bits = [value for value in (when, f"{team1} vs {team2}", event) if value]
        lines.append("• " + " — ".join(bits))
    return "\n".join(lines)


def _with_stale_notice(text: str, response: APIResponse) -> str:
    if not response.stale:
        return text
    return text + "\n\nShowing cached data while GGScore recovers from a temporary API failure."


async def results_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        response = await _get_json("/api/v2/matches", {"page": 1, "limit": 5})
        text = _with_stale_notice(format_played(response.body), response)
    except Exception as error:  # noqa: BLE001 — surface a safe message to chat
        text = f"Could not fetch results: {error}"
    if update.message:
        await update.message.reply_text(text)


async def schedule_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        response = await _get_json("/api/v2/upcoming_matches", {"page": 1, "limit": 5})
        text = _with_stale_notice(format_upcoming(response.body), response)
    except Exception as error:  # noqa: BLE001 — surface a safe message to chat
        text = f"Could not fetch schedule: {error}"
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
