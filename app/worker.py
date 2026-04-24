from __future__ import annotations

import asyncio

from pydantic import ValidationError

from app.core.logging import configure_logging, get_logger
from app.domain.models import Lead
from app.infrastructure.db import AsyncSessionLocal, dispose_engine
from app.infrastructure.redis import close_redis, init_redis
from app.services.actions import ActionService
from app.services.action_queue import ActionQueueService, LeadActionJob

logger = get_logger(__name__)


async def handle_job_failure(
    queue_service: ActionQueueService,
    raw_job: str,
    job: LeadActionJob,
    reason: str,
    error: str | None = None,
) -> None:
    if job.retry_count < queue_service.max_retries:
        retried_job = await queue_service.retry_job(raw_job, job)
        logger.warning(
            "lead_action_job_retried",
            extra={
                "lead_id": str(job.lead_id),
                "intent": job.intent,
                "score": job.score,
                "retry_count": retried_job.retry_count,
                "reason": reason,
                "error": error,
                "queue": queue_service.queue_name,
            },
        )
        return

    logger.error(
        "lead_action_job_failed_permanently",
        extra={
            "lead_id": str(job.lead_id),
            "intent": job.intent,
            "score": job.score,
            "retry_count": job.retry_count,
            "max_retries": queue_service.max_retries,
            "reason": reason,
            "error": error,
            "queue": queue_service.processing_queue_name,
        },
    )


async def run_worker() -> None:
    configure_logging()
    redis = await init_redis()
    queue_service = ActionQueueService(redis=redis)
    action_service = ActionService()

    logger.info("lead_action_worker_started")

    try:
        while True:
            raw_job: str | None = None
            job: LeadActionJob | None = None
            try:
                raw_job = await queue_service.claim_job(timeout=0)
                if raw_job is None:
                    continue

                try:
                    job = LeadActionJob.model_validate_json(raw_job)
                except ValidationError as exc:
                    logger.error(
                        "lead_action_job_failed_permanently",
                        extra={
                            "reason": "invalid_job",
                            "error": str(exc),
                            "queue": queue_service.processing_queue_name,
                            "raw_job": raw_job,
                        },
                    )
                    continue

                logger.info(
                    "lead_action_job_started",
                    extra={
                        "lead_id": str(job.lead_id),
                        "intent": job.intent,
                        "score": job.score,
                        "retry_count": job.retry_count,
                        "queue": queue_service.processing_queue_name,
                    },
                )

                async with AsyncSessionLocal() as session:
                    lead = await session.get(Lead, job.lead_id)

                if lead is None:
                    await handle_job_failure(
                        queue_service=queue_service,
                        raw_job=raw_job,
                        job=job,
                        reason="lead_not_found",
                    )
                    continue

                outcome = await action_service.handle_processed_lead(lead)
                if outcome == "failed":
                    await handle_job_failure(
                        queue_service=queue_service,
                        raw_job=raw_job,
                        job=job,
                        reason="action_failed",
                    )
                    continue

                await queue_service.acknowledge_job(raw_job)
                logger.info(
                    "lead_action_job_succeeded",
                    extra={
                        "lead_id": str(job.lead_id),
                        "intent": job.intent,
                        "score": job.score,
                        "retry_count": job.retry_count,
                        "outcome": outcome,
                        "queue": queue_service.processing_queue_name,
                    },
                )
            except Exception as exc:
                logger.exception(
                    "lead_action_job_failed",
                    extra={
                        "error": str(exc),
                        "queue": queue_service.processing_queue_name,
                    },
                )

                if raw_job is not None and job is not None:
                    await handle_job_failure(
                        queue_service=queue_service,
                        raw_job=raw_job,
                        job=job,
                        reason="worker_exception",
                        error=str(exc),
                    )
    finally:
        await close_redis(redis)
        await dispose_engine()
        logger.info("lead_action_worker_stopped")


def main() -> None:
    asyncio.run(run_worker())


if __name__ == "__main__":
    main()
