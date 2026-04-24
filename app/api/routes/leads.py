from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.leads import LeadCreateRequest, LeadListResponse, LeadResponse
from app.domain.enums import LeadIntent
from app.domain.models import Lead
from app.infrastructure.db import get_session
from app.infrastructure.redis import get_redis
from app.services.leads import LeadService

router = APIRouter(prefix="/leads", tags=["leads"])


def serialize_lead(lead: Lead) -> LeadResponse:
    return LeadResponse.model_validate(
        {
            "id": lead.id,
            "email": lead.email,
            "content": lead.content,
            "full_name": lead.full_name,
            "company": lead.company,
            "source": lead.source,
            "status": lead.status,
            "intent": lead.intent,
            "score": lead.score,
            "recommended_action": lead.lead_metadata.get("recommended_action"),
            "metadata": lead.lead_metadata,
            "created_at": lead.created_at,
            "updated_at": lead.updated_at,
        }
    )


@router.get("", response_model=LeadListResponse, status_code=status.HTTP_200_OK)
async def list_leads(
    session: AsyncSession = Depends(get_session),
    redis: Redis = Depends(get_redis),
    intent: LeadIntent | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> LeadListResponse:
    leads = await LeadService(session=session, redis=redis).list_leads(
        intent=intent,
        limit=limit,
    )
    return LeadListResponse(items=[serialize_lead(lead) for lead in leads])


@router.post("", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
async def create_lead(
    payload: LeadCreateRequest,
    session: AsyncSession = Depends(get_session),
    redis: Redis = Depends(get_redis),
) -> LeadResponse:
    lead = await LeadService(session=session, redis=redis).create_and_classify(payload=payload)
    return serialize_lead(lead)
