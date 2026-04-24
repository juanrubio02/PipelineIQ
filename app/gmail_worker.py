from __future__ import annotations

import asyncio

import httpx

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.infrastructure.gmail import GmailImapClient
from app.infrastructure.redis import close_redis, init_redis
from app.services.gmail_ingestion import GmailIngestionService

logger = get_logger(__name__)


async def run_gmail_worker() -> None:
    configure_logging()
    redis = await init_redis()
    api_client = httpx.AsyncClient(
        base_url=settings.internal_api_base_url,
        timeout=settings.internal_api_timeout_seconds,
    )

    logger.info("gmail_ingestion_worker_started")

    try:
        while True:
            if not settings.gmail_ingestion_enabled:
                logger.info("gmail_ingestion_disabled")
                await asyncio.sleep(settings.gmail_poll_interval_seconds)
                continue

            if settings.gmail_imap_username is None or settings.gmail_imap_password is None:
                logger.error("gmail_ingestion_missing_credentials")
                await asyncio.sleep(settings.gmail_poll_interval_seconds)
                continue

            gmail_client = GmailImapClient(
                host=settings.gmail_imap_host,
                port=settings.gmail_imap_port,
                username=settings.gmail_imap_username,
                password=settings.gmail_imap_password.get_secret_value(),
            )
            ingestion_service = GmailIngestionService(redis=redis, api_client=api_client)

            try:
                messages = await asyncio.to_thread(gmail_client.fetch_unread_messages)

                for message in messages:
                    try:
                        processed = await ingestion_service.process_message(message)
                        if processed:
                            await asyncio.to_thread(gmail_client.mark_as_seen, message.uid)
                    except Exception as exc:
                        logger.exception(
                            "gmail_email_processing_failed",
                            extra={
                                "message_id": message.message_id,
                                "sender_email": message.sender_email,
                                "uid": message.uid,
                                "error": str(exc),
                            },
                        )
            except Exception as exc:
                logger.exception(
                    "gmail_poll_failed",
                    extra={
                        "error": str(exc),
                    },
                )

            await asyncio.sleep(settings.gmail_poll_interval_seconds)
    finally:
        await api_client.aclose()
        await close_redis(redis)
        logger.info("gmail_ingestion_worker_stopped")


def main() -> None:
    asyncio.run(run_gmail_worker())


if __name__ == "__main__":
    main()
