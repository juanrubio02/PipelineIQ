from __future__ import annotations

import httpx
from redis.asyncio import Redis

from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.gmail import GmailMessage

logger = get_logger(__name__)


class GmailIngestionService:
    def __init__(self, redis: Redis, api_client: httpx.AsyncClient) -> None:
        self._redis = redis
        self._api_client = api_client
        self._processed_message_ids_key = settings.gmail_processed_message_ids_key

    async def process_message(self, message: GmailMessage) -> bool:
        logger.info(
            "gmail_email_fetched",
            extra={
                "message_id": message.message_id,
                "sender_email": message.sender_email,
                "uid": message.uid,
            },
        )

        if await self._redis.sismember(self._processed_message_ids_key, message.message_id):
            logger.info(
                "gmail_email_skipped",
                extra={
                    "message_id": message.message_id,
                    "reason": "already_processed",
                    "uid": message.uid,
                },
            )
            return True

        payload = {
            "email": message.sender_email,
            "content": self._build_content(message),
            "full_name": message.sender_name,
            "company": message.company,
            "source": settings.gmail_lead_source.value,
        }

        response = await self._api_client.post("/leads", json=payload)
        response.raise_for_status()

        await self._redis.sadd(self._processed_message_ids_key, message.message_id)
        logger.info(
            "gmail_email_processed",
            extra={
                "message_id": message.message_id,
                "sender_email": message.sender_email,
                "uid": message.uid,
            },
        )
        return True

    def _build_content(self, message: GmailMessage) -> str:
        parts = [part.strip() for part in (message.subject, message.body) if part and part.strip()]
        if parts:
            return "\n\n".join(parts)

        return "No subject or body content provided."
