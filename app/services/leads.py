from __future__ import annotations

from redis.asyncio import Redis
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.leads import LeadCreateRequest
from app.core.logging import get_logger
from app.domain.enums import LeadIntent, LeadStatus
from app.domain.models import Lead
from app.infrastructure.lead_history import LeadHistoryQueryService
from app.services.action_queue import ActionQueueService
from app.services.scoring import ScoringService

logger = get_logger(__name__)


class LeadService:
    def __init__(
        self,
        session: AsyncSession,
        redis: Redis,
        scoring_service: ScoringService | None = None,
        action_queue_service: ActionQueueService | None = None,
    ) -> None:
        self._session = session
        self._scoring_service = scoring_service or ScoringService(
            lead_history_query_service=LeadHistoryQueryService(session=session)
        )
        self._action_queue_service = action_queue_service or ActionQueueService(redis=redis)

    async def create_and_classify(self, payload: LeadCreateRequest) -> Lead:
        logger.info(
            "lead_received",
            extra={
                "email": payload.email,
                "source": payload.source,
            },
        )

        lead = Lead(
            email=str(payload.email),
            content=payload.content,
            full_name=payload.full_name,
            company=payload.company,
            source=payload.source,
            status=LeadStatus.NEW,
            intent=None,
            score=None,
            lead_metadata={},
        )

        try:
            self._session.add(lead)
            await self._session.flush()

            intent, score = await self._scoring_service.classify(
                content=payload.content,
                email=str(payload.email),
                company=payload.company,
                lead_id=lead.id,
            )
            logger.info(
                "lead_classified",
                extra={
                    "email": payload.email,
                    "intent": intent,
                    "score": score,
                },
            )

            lead.intent = intent
            lead.score = score
            lead.status = LeadStatus.PROCESSED
            lead.lead_metadata = {
                **lead.lead_metadata,
                "recommended_action": self._get_recommended_action(intent),
            }

            await self._session.commit()
            await self._session.refresh(lead)
        except Exception:
            await self._session.rollback()
            raise

        try:
            await self._action_queue_service.enqueue_lead_action(lead)
        except Exception as exc:
            logger.warning(
                "lead_action_job_push_failed",
                extra={
                    "lead_id": str(lead.id),
                    "intent": lead.intent,
                    "score": lead.score,
                    "error": str(exc),
                },
            )

        return lead

    async def list_leads(self, *, intent: LeadIntent | None = None, limit: int = 50) -> list[Lead]:
        statement = select(Lead).order_by(Lead.created_at.desc()).limit(limit)
        if intent is not None:
            statement = statement.where(Lead.intent == intent)

        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def get_metrics(self) -> dict[str, float | int]:
        statement = select(
            func.count(Lead.id),
            func.coalesce(
                func.sum(case((Lead.intent == LeadIntent.HIGH, 1), else_=0)),
                0,
            ),
            func.coalesce(func.avg(Lead.score), 0),
        )
        result = await self._session.execute(statement)
        total_leads, high_intent_leads, avg_score = result.one()

        total_leads = int(total_leads)
        high_intent_leads = int(high_intent_leads)
        avg_score_value = float(avg_score or 0)
        conversion_rate_estimate = (
            (high_intent_leads / total_leads) * 100 if total_leads > 0 else 0.0
        )

        return {
            "total_leads": total_leads,
            "high_intent_leads": high_intent_leads,
            "conversion_rate_estimate": round(conversion_rate_estimate, 2),
            "avg_score": round(avg_score_value, 2),
        }

    def _get_recommended_action(self, intent: LeadIntent) -> str:
        if intent == LeadIntent.HIGH:
            return "Contact immediately"

        if intent == LeadIntent.MEDIUM:
            return "Follow up"

        return "Nurture / ignore"
