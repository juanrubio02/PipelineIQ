from __future__ import annotations

from dataclasses import dataclass

from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class HealthStatus:
    status: str
    database: str
    redis: str


class HealthService:
    def __init__(self, session: AsyncSession, redis: Redis) -> None:
        self._session = session
        self._redis = redis

    async def check(self) -> HealthStatus:
        database_status = await self._check_database()
        redis_status = await self._check_redis()
        overall_status = "ok" if database_status == "ok" and redis_status == "ok" else "degraded"
        return HealthStatus(status=overall_status, database=database_status, redis=redis_status)

    async def _check_database(self) -> str:
        try:
            await self._session.execute(text("SELECT 1"))
        except Exception:
            return "unavailable"
        return "ok"

    async def _check_redis(self) -> str:
        try:
            await self._redis.ping()
        except Exception:
            return "unavailable"
        return "ok"
