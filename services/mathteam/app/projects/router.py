"""Project application and progress REST API."""
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from app.api.deps import DB, CurrentUser, require_permission
from app.core.exceptions import BusinessError
from app.documents import service as document_service
from app.models.user import User
from app.projects import service
from app.projects.models import Project
from app.projects.schemas import (
    ProjectCreate,
    ProjectDetailOut,
    ProjectProgressCreate,
    ProjectProgressOut,
    ProjectReviewPayload,
    ProjectSummaryOut,
    ProjectUpdate,
)
from app.schemas.common import Page

router = APIRouter(prefix="/projects", tags=["项目申报"])
ProjectViewer = Annotated[User, Depends(require_permission("projects.view"))]
ProjectCreator = Annotated[User, Depends(require_permission("projects.create"))]
ProjectApprover = Annotated[User, Depends(require_permission("projects.approve"))]


def _get_project(db, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise BusinessError("项目不存在", code=40430, http_status=404)
    return project


@router.get("", response_model=Page[ProjectSummaryOut], summary="项目列表")
def list_projects(
    current: ProjectViewer,
    db: DB,
    scope: Annotated[str, Query(pattern="^(home|my|review|all)$")] = "home",
    keyword: Annotated[str | None, Query(max_length=160)] = None,
    project_type: Annotated[str | None, Query(max_length=40)] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[ProjectSummaryOut]:
    items, total = service.list_projects(
        db,
        current,
        scope=scope,
        keyword=keyword,
        project_type=project_type,
        skip=skip,
        limit=limit,
    )
    return Page(items=items, total=total, skip=skip, limit=limit)


@router.post(
    "",
    response_model=ProjectDetailOut,
    status_code=201,
    summary="创建项目申报草稿",
)
def create_project(
    payload: ProjectCreate,
    current: ProjectCreator,
    db: DB,
) -> dict:
    project = service.create_project(db, current, payload)
    return service.project_detail(db, project)


@router.get("/{project_id}", response_model=ProjectDetailOut, summary="项目详情")
def project_detail(
    project_id: int,
    current: ProjectViewer,
    db: DB,
) -> dict:
    project = _get_project(db, project_id)
    if not service.can_view(db, project, current):
        raise BusinessError("无权查看该项目", code=40334, http_status=403)
    return service.project_detail(db, project)


@router.patch(
    "/{project_id}",
    response_model=ProjectDetailOut,
    summary="修改项目草稿",
)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current: ProjectCreator,
    db: DB,
) -> dict:
    project = _get_project(db, project_id)
    updated = service.update_project(db, current, project, payload)
    return service.project_detail(db, updated)


@router.post(
    "/{project_id}/submit",
    response_model=ProjectDetailOut,
    summary="提交项目申报",
)
def submit_project(
    project_id: int,
    current: ProjectCreator,
    db: DB,
) -> dict:
    project = _get_project(db, project_id)
    submitted = service.submit_project(db, current, project)
    return service.project_detail(db, submitted)


@router.post(
    "/{project_id}/review",
    response_model=ProjectDetailOut,
    summary="审批项目申报",
)
def review_project(
    project_id: int,
    payload: ProjectReviewPayload,
    current: ProjectApprover,
    db: DB,
) -> dict:
    project = _get_project(db, project_id)
    reviewed = service.review_project(
        db, current, project, payload.decision, payload.review_note
    )
    return service.project_detail(db, reviewed)


@router.post(
    "/{project_id}/progress",
    response_model=ProjectProgressOut,
    status_code=201,
    summary="发布项目进展",
)
def add_project_progress(
    project_id: int,
    payload: ProjectProgressCreate,
    current: ProjectCreator,
    db: DB,
) -> dict:
    project = _get_project(db, project_id)
    progress = service.add_progress(db, current, project, payload)
    return service.progress_dict(db, progress)


@router.post(
    "/{project_id}/documents",
    status_code=201,
    summary="上传项目申报或过程文档",
)
async def upload_project_document(
    project_id: int,
    current: ProjectCreator,
    db: DB,
    file: UploadFile = File(...),
    title: Annotated[str | None, Form(max_length=200)] = None,
    category: Annotated[str, Form(max_length=40)] = "project_application",
    tags: Annotated[str, Form(max_length=500)] = "",
) -> dict:
    project = _get_project(db, project_id)
    if project.owner_id != current.id:
        raise BusinessError(
            "只有项目负责人可以上传项目文档",
            code=40335,
            http_status=403,
        )
    document = await document_service.create_from_upload(
        db,
        current,
        file,
        title=title,
        category=category,
        source_type="project",
        project_id=project.id,
        tags=[tag.strip() for tag in tags.split(",") if tag.strip()],
    )
    return document_service.serialize(db, document, include_markdown=True)
