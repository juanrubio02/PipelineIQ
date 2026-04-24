from __future__ import annotations

from fastapi import APIRouter, Depends, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.metrics import MetricsResponse
from app.infrastructure.db import get_session
from app.infrastructure.redis import get_redis
from app.services.leads import LeadService

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("", response_model=MetricsResponse, status_code=status.HTTP_200_OK)
async def get_metrics(
    session: AsyncSession = Depends(get_session),
    redis: Redis = Depends(get_redis),
) -> MetricsResponse:
    metrics = await LeadService(session=session, redis=redis).get_metrics()
    return MetricsResponse.model_validate(metrics)
