from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel
from redis.asyncio import Redis

from app.core.config import settings
from app.core.logging import get_logger
from app.domain.enums import LeadIntent
from app.domain.models import Lead

logger = get_logger(__name__)


class LeadActionJob(BaseModel):
    lead_id: UUID
    intent: LeadIntent | None
    score: int | None
    retry_count: int = 0


class ActionQueueService:
    def __init__(
        self,
        redis: Redis,
        queue_name: str | None = None,
        processing_queue_name: str | None = None,
        max_retries: int | None = None,
    ) -> None:
        self._redis = redis
        self._queue_name = queue_name or settings.lead_action_queue_name
        self._processing_queue_name = processing_queue_name or settings.lead_action_processing_queue_name
        self._max_retries = max_retries if max_retries is not None else settings.lead_action_max_retries

    @property
    def queue_name(self) -> str:
        return self._queue_name

    @property
    def processing_queue_name(self) -> str:
        return self._processing_queue_name

    @property
    def max_retries(self) -> int:
        return self._max_retries

    async def enqueue_lead_action(self, lead: Lead) -> None:
        job = LeadActionJob(
            lead_id=lead.id,
            intent=lead.intent,
            score=lead.score,
            retry_count=0,
        )
        await self._redis.lpush(self._queue_name, job.model_dump_json())
        logger.info(
            "lead_action_job_pushed",
            extra={
                "lead_id": str(job.lead_id),
                "intent": job.intent,
                "score": job.score,
                "retry_count": job.retry_count,
                "queue": self._queue_name,
            },
        )

    async def claim_job(self, timeout: int = 0) -> str | None:
        return await self._redis.brpoplpush(
            self._queue_name,
            self._processing_queue_name,
            timeout=timeout,
        )

    async def acknowledge_job(self, raw_job: str) -> None:
        await self._redis.lrem(self._processing_queue_name, 1, raw_job)

    async def retry_job(self, raw_job: str, job: LeadActionJob) -> LeadActionJob:
        retried_job = job.model_copy(update={"retry_count": job.retry_count + 1})
        async with self._redis.pipeline(transaction=True) as pipeline:
            pipeline.lpush(self._queue_name, retried_job.model_dump_json())
            pipeline.lrem(self._processing_queue_name, 1, raw_job)
            await pipeline.execute()
        return retried_job
