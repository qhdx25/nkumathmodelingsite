"""Document library schemas."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.projects.schemas import ProjectPerson

DocumentCategory = Literal[
    "meeting_minutes",
    "project_application",
    "project_progress",
    "report",
    "policy",
    "other",
]
DocumentSourceType = Literal["meeting", "project", "general"]


class MarkdownDocumentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    category: DocumentCategory
    source_type: DocumentSourceType = "general"
    project_id: int | None = None
    tags: list[str] = Field(default_factory=list, max_length=20)
    markdown: str = Field(min_length=1, max_length=2_000_000)

    @field_validator("title", "markdown", mode="before")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        return str(value).strip()


class MarkdownDocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    category: DocumentCategory | None = None
    project_id: int | None = None
    tags: list[str] | None = Field(default=None, max_length=20)
    markdown: str | None = Field(default=None, min_length=1, max_length=2_000_000)


class DocumentOut(BaseModel):
    id: int
    title: str
    category: str
    source_type: str
    project_id: int | None
    project_title: str | None
    owner: ProjectPerson
    original_name: str | None
    tags: list[str]
    size: int
    excerpt: str
    markdown: str | None = None
    download_url: str
    created_at: datetime
    updated_at: datetime
