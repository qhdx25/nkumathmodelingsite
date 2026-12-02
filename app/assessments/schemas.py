"""线上测试接口的请求与响应 Schema。"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.assessments.models import (
    AssessmentFileKind,
    AssessmentStatus,
)
from app.schemas.user import UserBrief


class AssessmentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=3000)
    instructions: str | None = Field(default=None, max_length=8000)
    start_at: datetime
    end_at: datetime
    max_score: int = Field(default=100, ge=1, le=1000)

    @model_validator(mode="after")
    def validate_window(self):
        if self.end_at <= self.start_at:
            raise ValueError("测试结束时间必须晚于开始时间")
        return self


class AssessmentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=3000)
    instructions: str | None = Field(default=None, max_length=8000)
    start_at: datetime | None = None
    end_at: datetime | None = None
    max_score: int | None = Field(default=None, ge=1, le=1000)

    @model_validator(mode="after")
    def validate_window(self):
        if (
            self.start_at is not None
            and self.end_at is not None
            and self.end_at <= self.start_at
        ):
            raise ValueError("测试结束时间必须晚于开始时间")
        return self


class AssessmentFileOut(BaseModel):
    id: int
    kind: AssessmentFileKind
    name: str
    mime_type: str
    size: int
    download_url: str
    created_at: datetime


class GradeOut(BaseModel):
    score: float
    comment: str | None
    grader: UserBrief | None = None
    graded_at: datetime


class SubmissionFileOut(BaseModel):
    id: int
    name: str
    mime_type: str
    size: int
    download_url: str


class SubmissionVersionOut(BaseModel):
    id: int
    version_no: int
    submitted_at: datetime
    files: list[SubmissionFileOut] = Field(default_factory=list)
    grade: GradeOut | None = None


class SubmissionOut(BaseModel):
    id: int
    assessment_id: int
    user_id: int
    latest_version: int
    submitted_at: datetime | None = None
    files: list[SubmissionFileOut] = Field(default_factory=list)
    grade: GradeOut | None = None
    is_graded: bool = False


class SubmissionDetailOut(SubmissionOut):
    versions: list[SubmissionVersionOut] = Field(default_factory=list)


class AssessmentOut(BaseModel):
    id: int
    title: str
    description: str | None
    instructions: str | None
    start_at: datetime
    end_at: datetime
    max_score: int
    status: AssessmentStatus
    phase: Literal["draft", "upcoming", "open", "ended", "closed"]
    can_enter: bool
    created_by: int
    creator: UserBrief | None = None
    files: list[AssessmentFileOut] = Field(default_factory=list)
    my_submission: SubmissionOut | None = None
    submission_count: int = 0
    pending_count: int = 0
    graded_count: int = 0
    created_at: datetime
    published_at: datetime | None


class TeacherSubmissionOut(BaseModel):
    submission_id: int
    student: UserBrief
    latest_version: int
    version_count: int
    submitted_at: datetime
    file_count: int
    is_graded: bool
    score: float | None = None


class AssessmentStatsOut(BaseModel):
    participant_count: int
    submitted_count: int
    pending_count: int
    graded_count: int
    submission_version_count: int
    average_score: float | None = None
    highest_score: float | None = None
    lowest_score: float | None = None


class AssessmentResultOut(BaseModel):
    assessment_id: int
    title: str
    score: float
    max_score: int
    rank: int
    participant_count: int
    submission_version: int
    comment: str | None
    graded_at: datetime


class GradePayload(BaseModel):
    score: float = Field(ge=0)
    comment: str | None = Field(default=None, max_length=5000)
