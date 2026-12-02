"""资金审批模块的请求与响应 Schema。"""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.funding.models import FundingStatus
from app.schemas.user import UserBrief

FundingCategory = Literal["activity", "travel", "material", "contest", "other"]


class FundingRequestCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    category: FundingCategory
    amount: Decimal = Field(gt=0, le=1_000_000, max_digits=12, decimal_places=2)
    purpose: str = Field(min_length=5, max_length=3000)
    budget_details: str | None = Field(default=None, max_length=5000)
    expected_date: date | None = None

    @field_validator("title", "purpose", "budget_details", mode="before")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return str(value).strip()


class FundingReviewPayload(BaseModel):
    decision: Literal["approve", "reject"]
    review_note: str | None = Field(default=None, max_length=500)

    @field_validator("review_note", mode="before")
    @classmethod
    def strip_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None


class FundingRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    applicant_id: int
    title: str
    category: str
    amount: float
    purpose: str
    budget_details: str | None
    expected_date: date | None
    status: FundingStatus
    review_note: str | None
    reviewed_by: int | None
    created_at: datetime
    updated_at: datetime
    reviewed_at: datetime | None


class FundingTimelineEvent(BaseModel):
    id: int
    action: str
    operator: UserBrief
    note: str | None
    created_at: datetime


class FundingRequestDetail(FundingRequestOut):
    applicant: UserBrief
    timeline: list[FundingTimelineEvent] = Field(default_factory=list)


class FundingStats(BaseModel):
    total: int
    pending: int
    approved: int
    rejected: int
    approved_amount: float
