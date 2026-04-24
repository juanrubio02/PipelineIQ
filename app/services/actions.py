from __future__ import annotations

from app.core.config import settings
from app.core.logging import get_logger
from app.domain.enums import LeadIntent
from app.domain.models import Lead
from app.infrastructure.slack import SlackClient

logger = get_logger(__name__)


class ActionService:
    def __init__(self, slack_client: SlackClient | None = None) -> None:
        self._slack_client = slack_client

        if self._slack_client is None and settings.slack_webhook_url is not None:
            self._slack_client = SlackClient(settings.slack_webhook_url.get_secret_value())

    async def handle_processed_lead(self, lead: Lead) -> str:
        if lead.intent != LeadIntent.HIGH:
            return "skipped"

        logger.info(
            "lead_action_triggered",
            extra={
                "email": lead.email,
                "intent": lead.intent,
                "score": lead.score,
            },
        )

        if not settings.slack_notifications_enabled:
            logger.info(
                "slack_notification_skipped",
                extra={
                    "email": lead.email,
                    "reason": "disabled",
                },
            )
            return "skipped"

        if self._slack_client is None:
            logger.warning(
                "slack_notification_failed",
                extra={
                    "email": lead.email,
                    "reason": "missing_webhook_url",
                },
            )
            return "failed"

        try:
            await self._slack_client.send_message(self._build_message(lead))
        except Exception as exc:
            logger.warning(
                "slack_notification_failed",
                extra={
                    "email": lead.email,
                    "intent": lead.intent,
                    "score": lead.score,
                    "error": str(exc),
                },
            )
            return "failed"

        logger.info(
            "slack_notification_sent",
            extra={
                "email": lead.email,
                "intent": lead.intent,
                "score": lead.score,
            },
        )
        return "sent"

    def _build_message(self, lead: Lead) -> str:
        company = lead.company or "N/A"
        score = lead.score if lead.score is not None else "N/A"
        intent = lead.intent.value if lead.intent is not None else "N/A"
        content_preview = self._shorten_content(lead.content)

        return (
            "High-value lead detected\n"
            f"Email: {lead.email}\n"
            f"Company: {company}\n"
            f"Intent: {intent}\n"
            f"Score: {score}\n"
            f"Content: {content_preview}"
        )

    def _shorten_content(self, content: str, max_length: int = 200) -> str:
        normalized_content = " ".join(content.split())
        if len(normalized_content) <= max_length:
            return normalized_content

        return f"{normalized_content[: max_length - 3]}..."
