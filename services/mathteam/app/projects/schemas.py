"""Project request and response schemas."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.projects.models import ProjectStatus
from app.schemas.user import UserBrief

ProjectType = Literal[
    "academic",
    "competition",
    "training",
    "activity",
    "publication",
    "other",
]


class ProjectMemberInput(BaseModel):
    user_id: int
    role: str = Field(default="成员", min_length=1, max_length=60)


class ProjectCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    project_type: ProjectType
    summary: str = Field(min_length=10, max_length=500)
    description: str = Field(default="", max_length=50000)
    start_date: date
    end_date: date
    estimated_budget: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        le=10_000_000,
        max_digits=12,
        decimal_places=2,
    )
    members: list[ProjectMemberInput] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("结束日期不能早于开始日期")
        return self

    @field_validator("title", "summary", "description", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return str(value).strip()


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    project_type: ProjectType | None = None
    summary: str | None = Field(default=None, min_length=10, max_length=500)
    description: str | None = Field(default=None, max_length=50000)
    start_date: date | None = None
    end_date: date | None = None
    estimated_budget: Decimal | None = Field(
        default=None,
        ge=0,
        le=10_000_000,
        max_digits=12,
        decimal_places=2,
    )
    actual_budget: Decimal | None = Field(
        default=None,
        ge=0,
        le=10_000_000,
        max_digits=12,
        decimal_places=2,
    )
    members: list[ProjectMemberInput] | None = Field(default=None, max_length=100)


class ProjectReviewPayload(BaseModel):
    decision: Literal["approve", "reject"]
    review_note: str | None = Field(default=None, max_length=1000)


class ProjectProgressCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    content: str = Field(min_length=2, max_length=20000)
    progress_percent: int = Field(ge=0, le=100)


class ProjectPerson(BaseModel):
    id: int
    username: str
    real_name: str | None = None
    school: str | None = None
    college: str | None = None


class ProjectMemberOut(BaseModel):
    user: ProjectPerson
    role: str
    joined_at: datetime


class ProjectProgressOut(BaseModel):
    id: int
    title: str
    content: str
    progress_percent: int
    author: ProjectPerson
    created_at: datetime


class ProjectTimelineOut(BaseModel):
    id: int
    action: str
    operator: ProjectPerson
    note: str | None
    created_at: datetime


class ProjectSummaryOut(BaseModel):
    id: int
    title: str
    project_type: str
    summary: str
    status: ProjectStatus
    owner: ProjectPerson
    start_date: date
    end_date: date
    estimated_budget: float
    actual_budget: float | None
    members: list[ProjectMemberOut]
    latest_progress: ProjectProgressOut | None
    document_count: int
    created_at: datetime
    updated_at: datetime


class ProjectDetailOut(ProjectSummaryOut):
    description: str
    review_note: str | None
    reviewer: ProjectPerson | None
    submitted_at: datetime | None
    reviewed_at: datetime | None
    progress: list[ProjectProgressOut]
    timeline: list[ProjectTimelineOut]


class ProjectHomeItem(BaseModel):
    id: int
    title: str
    project_type: str
    summary: str
    owner: ProjectPerson
    end_date: date
    estimated_budget: float
    member_count: int
    progress_percent: int
    latest_progress: ProjectProgressOut | None
