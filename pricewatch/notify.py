"""Send alerts to Telegram, Discord or any webhook. Configured with environment variables."""

from __future__ import annotations

import logging
import os

import httpx

log = logging.getLogger(__name__)


def send(message: str, client: httpx.Client | None = None) -> list[str]:
    """Send ``message`` to every configured channel. Returns the channels that succeeded."""
    client = client or httpx.Client(timeout=15)
    sent = []

    token, chat_id = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if token and chat_id:
        if _post(
            client,
            f"https://api.telegram.org/bot{token}/sendMessage",
            {"chat_id": chat_id, "text": message, "disable_web_page_preview": True},
        ):
            sent.append("telegram")

    discord = os.getenv("DISCORD_WEBHOOK_URL")
    if discord and _post(client, discord, {"content": message}):
        sent.append("discord")

    generic = os.getenv("WEBHOOK_URL")
    if generic and _post(client, generic, {"text": message}):
        sent.append("webhook")

    if not sent:
        log.info("No notification channel configured; alert printed only.")
    return sent


def _post(client: httpx.Client, url: str, payload: dict) -> bool:
    try:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        return True
    except httpx.HTTPError as exc:
        log.warning("Notification failed (%s): %s", url.split("/")[2], exc)
        return False
