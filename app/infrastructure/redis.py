from __future__ import annotations

from fastapi import Request
from redis.asyncio import Redis, from_url

from app.core.config import settings


async def init_redis() -> Redis:
    redis_client = from_url(settings.redis_url, decode_responses=True)
    await redis_client.ping()
    return redis_client


async def get_redis(request: Request) -> Redis:
    redis_client: Redis | None = getattr(request.app.state, "redis", None)
    if redis_client is None:
        raise RuntimeError("Redis client is not initialized")

    return redis_client


async def close_redis(redis: Redis | None) -> None:
    if redis is None:
        return

    await redis.aclose()
