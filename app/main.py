from __future__ import annotations

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.api.routes.leads import router as leads_router
from app.api.routes.metrics import router as metrics_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.infrastructure.db import dispose_engine
from app.infrastructure.redis import close_redis, init_redis

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    logger.info("application_starting", extra={"app_name": settings.app_name, "env": settings.app_env})
    app.state.redis = None
    app.state.redis = await init_redis()

    try:
        yield
    finally:
        await close_redis(getattr(app.state, "redis", None))
        app.state.redis = None
        await dispose_engine()
        logger.info("application_stopped", extra={"app_name": settings.app_name})


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(leads_router)
app.include_router(metrics_router)
