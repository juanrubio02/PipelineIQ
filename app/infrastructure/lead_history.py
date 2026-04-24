from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import Lead


class LeadHistoryQueryService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_similar_leads(
        self,
        email: str,
        company: str | None,
        exclude_lead_id: UUID,
        limit: int = 50,
    ) -> list[Lead]:
        email_domain = self._extract_email_domain(email)
        filters = [Lead.id != exclude_lead_id, Lead.intent.is_not(None)]

        similarity_clauses = []
        if email_domain:
            similarity_clauses.append(func.lower(func.split_part(Lead.email, "@", 2)) == email_domain)

        normalized_company = self._normalize_company(company)
        if normalized_company:
            similarity_clauses.append(func.lower(Lead.company) == normalized_company)

        if not similarity_clauses:
            return []

        statement = (
            select(Lead)
            .where(*filters, or_(*similarity_clauses))
            .order_by(Lead.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    def _extract_email_domain(self, email: str) -> str | None:
        _, separator, domain = email.strip().lower().partition("@")
        return domain if separator and domain else None

    def _normalize_company(self, company: str | None) -> str | None:
        if company is None:
            return None

        normalized_company = company.strip().lower()
        return normalized_company or None
