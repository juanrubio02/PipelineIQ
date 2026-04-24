from __future__ import annotations

from enum import StrEnum


class LeadStatus(StrEnum):
    NEW = "NEW"
    PROCESSED = "PROCESSED"
    PROCESSING = "PROCESSING"
    QUALIFIED = "QUALIFIED"
    REJECTED = "REJECTED"


class LeadSource(StrEnum):
    WEBSITE = "WEBSITE"
    REFERRAL = "REFERRAL"
    IMPORT = "IMPORT"
    API = "API"


class LeadIntent(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
