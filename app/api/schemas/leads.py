from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.domain.enums import LeadIntent, LeadSource, LeadStatus


class LeadCreateRequest(BaseModel):
    email: EmailStr
    content: str
    full_name: str | None = None
    company: str | None = None
    source: LeadSource

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        content = value.strip()
        if not content:
            raise ValueError("content must not be empty")
        return content


class LeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    content: str
    full_name: str | None
    company: str | None
    source: LeadSource
    status: LeadStatus
    intent: LeadIntent | None
    score: int | None = Field(default=None, ge=0, le=100)
    recommended_action: str | None
    metadata: dict[str, object]
    created_at: datetime
    updated_at: datetime


class LeadListResponse(BaseModel):
    items: list[LeadResponse]
