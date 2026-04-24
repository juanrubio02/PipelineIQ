from __future__ import annotations

from pydantic import BaseModel, Field


class MetricsResponse(BaseModel):
    total_leads: int = Field(ge=0)
    high_intent_leads: int = Field(ge=0)
    conversion_rate_estimate: float = Field(ge=0)
    avg_score: float = Field(ge=0)
