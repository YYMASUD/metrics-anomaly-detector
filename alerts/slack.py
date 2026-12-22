"""Slack alert client via Incoming Webhook; console fallback when not configured."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import httpx

if TYPE_CHECKING:
    from alerts.manager import Incident

logger = logging.getLogger(__name__)


class SlackClient:
    """Sends incident alerts to Slack via Incoming Webhook.

    Falls back to console logging when webhook_url is empty or requests fail.
    """

    def __init__(self, webhook_url: str = "") -> None:
        self.webhook_url = webhook_url
        self._client = httpx.Client(timeout=10.0)

    def send_incidents(self, incidents: list[Incident]) -> None:
        if not incidents:
            return
        if not self.webhook_url:
            for inc in incidents:
                logger.info(
                    "[CONSOLE ALERT] service=%s metric=%s severity=%s start=%s",
                    inc.key.service,
                    inc.key.metric,
                    inc.severity,
                    inc.first_seen,
                )
            return
        blocks = self._build_blocks(incidents)
        try:
            resp = self._client.post(
                self.webhook_url,
                json={"text": "Incident", "blocks": blocks},
            )
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error("Slack send failed: %s", exc)
            for inc in incidents:
                logger.warning("[CONSOLE ALERT] %s", inc.key)

    def _build_blocks(self, incidents: list[Incident]) -> list[dict]:
        blocks = []
        for inc in incidents:
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f":rotating_light: *{inc.severity.upper()}* incident "
                            f"on `{inc.key.service}` for `{inc.key.metric}`\n"
                            f"first_seen: {inc.first_seen.isoformat()} "
                            f"last_seen: {inc.last_seen.isoformat()} "
                            f"anomalies: {len(inc.anomalies)}"
                        ),
                    },
                }
            )
        blocks.append(
            {
                "type": "divider",
            }
        )
        return blocks