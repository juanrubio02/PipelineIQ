from __future__ import annotations

from uuid import UUID

from app.core.logging import get_logger
from app.domain.enums import LeadIntent
from app.domain.models import Lead
from app.infrastructure.lead_history import LeadHistoryQueryService

logger = get_logger(__name__)


class ScoringService:
    def __init__(self, lead_history_query_service: LeadHistoryQueryService) -> None:
        self._lead_history_query_service = lead_history_query_service

    async def classify(
        self,
        *,
        content: str,
        email: str,
        company: str | None,
        lead_id: UUID,
    ) -> tuple[LeadIntent, int]:
        similar_leads = await self._lead_history_query_service.find_similar_leads(
            email=email,
            company=company,
            exclude_lead_id=lead_id,
        )

        normalized_content = content.lower()

        if "urgent" in normalized_content:
            intent, score = LeadIntent.HIGH, 90
        elif "budget" in normalized_content or "price" in normalized_content:
            intent, score = LeadIntent.MEDIUM, 60
        else:
            intent, score = LeadIntent.LOW, 20

        contextual_intent, contextual_score = self._apply_historical_context(
            similar_leads=similar_leads,
            company=company,
            base_intent=intent,
            base_score=score,
        )

        return contextual_intent, contextual_score

    def _apply_historical_context(
        self,
        *,
        similar_leads: list[Lead],
        company: str | None,
        base_intent: LeadIntent,
        base_score: int,
    ) -> tuple[LeadIntent, int]:
        if not similar_leads:
            return base_intent, base_score

        normalized_company = company.strip().lower() if company and company.strip() else None
        company_high_leads = [
            lead
            for lead in similar_leads
            if normalized_company
            and lead.company is not None
            and lead.company.strip().lower() == normalized_company
            and lead.intent == LeadIntent.HIGH
        ]
        if len(company_high_leads) > 2:
            logger.info(
                "lead_scoring_context_applied",
                extra={
                    "reason": "company_high_history",
                    "company": company,
                    "base_intent": base_intent,
                    "base_score": base_score,
                    "similar_lead_count": len(similar_leads),
                    "company_high_count": len(company_high_leads),
                    "final_intent": LeadIntent.HIGH,
                    "final_score": 95,
                },
            )
            return LeadIntent.HIGH, 95

        high_count = sum(1 for lead in similar_leads if lead.intent == LeadIntent.HIGH)
        low_count = sum(1 for lead in similar_leads if lead.intent == LeadIntent.LOW)
        adjusted_score = base_score
        reasons: list[str] = []

        if high_count >= 2:
            adjusted_score = min(100, adjusted_score + 15)
            reasons.append("high_history_boost")

        if low_count > 0:
            adjusted_score = max(0, adjusted_score - 10)
            reasons.append("low_history_penalty")

        if adjusted_score == base_score:
            return base_intent, base_score

        adjusted_intent = self._intent_from_score(adjusted_score)
        logger.info(
            "lead_scoring_context_applied",
            extra={
                "reason": ",".join(reasons),
                "company": company,
                "base_intent": base_intent,
                "base_score": base_score,
                "similar_lead_count": len(similar_leads),
                "high_count": high_count,
                "low_count": low_count,
                "final_intent": adjusted_intent,
                "final_score": adjusted_score,
            },
        )
        return adjusted_intent, adjusted_score

    def _intent_from_score(self, score: int) -> LeadIntent:
        if score >= 80:
            return LeadIntent.HIGH

        if score >= 50:
            return LeadIntent.MEDIUM

        return LeadIntent.LOW
