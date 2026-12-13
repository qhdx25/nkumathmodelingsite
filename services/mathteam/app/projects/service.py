"""Project application, approval, membership and progress services."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.access.service import has_permission
from app.core.exceptions import BusinessError
from app.documents.models import Document
from app.models.message import Notification
from app.models.user import User
from app.projects.models import (
    Project,
    ProjectApprovalEvent,
    ProjectMember,
    ProjectProgress,
    ProjectStatus,
)
from app.projects.schemas import (
    ProjectCreate,
    ProjectProgressCreate,
    ProjectUpdate,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def person(user: User | None) -> dict:
    return {
        "id": user.id if user else 0,
        "username": user.username if user else "unknown",
        "real_name": user.real_name if user else None,
        "school": user.school if user else None,
        "college": user.college if user else None,
    }


def is_owner(project: Project, current: User) -> bool:
    return project.owner_id == current.id


def is_member(db: Session, project_id: int, user_id: int) -> bool:
    return db.scalar(
        select(ProjectMember.project_id).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    ) is not None


def can_review(db: Session, current: User) -> bool:
    return has_permission(db, current, "projects.approve")


def can_view(db: Session, project: Project, current: User) -> bool:
    return (
        project.status in {ProjectStatus.APPROVED, ProjectStatus.ARCHIVED}
        or is_owner(project, current)
        or is_member(db, project.id, current.id)
        or can_review(db, current)
    )


def member_rows(db: Session, project_id: int) -> list[dict]:
    rows = db.execute(
        select(ProjectMember, User)
        .join(User, User.id == ProjectMember.user_id)
        .where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.joined_at, User.id)
    ).all()
    return [
        {
            "user": person(user),
            "role": member.role,
            "joined_at": member.joined_at,
        }
        for member, user in rows
    ]


def progress_dict(db: Session, progress: ProjectProgress) -> dict:
    return {
        "id": progress.id,
        "title": progress.title,
        "content": progress.content,
        "progress_percent": progress.progress_percent,
        "author": person(db.get(User, progress.author_id)),
        "created_at": progress.created_at,
    }


def latest_progress(db: Session, project_id: int) -> ProjectProgress | None:
    return db.scalar(
        select(ProjectProgress)
        .where(ProjectProgress.project_id == project_id)
        .order_by(ProjectProgress.created_at.desc(), ProjectProgress.id.desc())
        .limit(1)
    )


def project_summary(db: Session, project: Project) -> dict:
    latest = latest_progress(db, project.id)
    document_count = int(
        db.scalar(
            select(func.count())
            .select_from(Document)
            .where(Document.project_id == project.id)
        )
        or 0
    )
    return {
        "id": project.id,
        "title": project.title,
        "project_type": project.project_type,
        "summary": project.summary,
        "status": project.status,
        "owner": person(db.get(User, project.owner_id)),
        "start_date": project.start_date,
        "end_date": project.end_date,
        "estimated_budget": float(project.estimated_budget or 0),
        "actual_budget": (
            float(project.actual_budget)
            if project.actual_budget is not None
            else None
        ),
        "members": member_rows(db, project.id),
        "latest_progress": progress_dict(db, latest) if latest else None,
        "document_count": document_count,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
    }


def project_detail(db: Session, project: Project) -> dict:
    progress = list(
        db.scalars(
            select(ProjectProgress)
            .where(ProjectProgress.project_id == project.id)
            .order_by(ProjectProgress.created_at.desc(), ProjectProgress.id.desc())
        ).all()
    )
    events = db.execute(
        select(ProjectApprovalEvent, User)
        .join(User, User.id == ProjectApprovalEvent.operator_id)
        .where(ProjectApprovalEvent.project_id == project.id)
        .order_by(ProjectApprovalEvent.created_at, ProjectApprovalEvent.id)
    ).all()
    reviewer = db.get(User, project.reviewer_id) if project.reviewer_id else None
    return {
        **project_summary(db, project),
        "description": project.description,
        "review_note": project.review_note,
        "reviewer": person(reviewer) if reviewer else None,
        "submitted_at": project.submitted_at,
        "reviewed_at": project.reviewed_at,
        "progress": [progress_dict(db, item) for item in progress],
        "timeline": [
            {
                "id": event.id,
                "action": event.action,
                "operator": person(operator),
                "note": event.note,
                "created_at": event.created_at,
            }
            for event, operator in events
        ],
    }


def _replace_members(
    db: Session, project: Project, members: list
) -> None:
    desired: dict[int, str] = {project.owner_id: "负责人"}
    for member in members:
        desired[member.user_id] = member.role.strip() or "成员"
    users = list(
        db.scalars(select(User).where(User.id.in_(desired))).all()
    )
    if len(users) != len(desired):
        raise BusinessError("项目成员中包含不存在的用户", code=40030)
    existing = {
        row.user_id: row
        for row in db.scalars(
            select(ProjectMember).where(
                ProjectMember.project_id == project.id
            )
        ).all()
    }
    for user_id, role in desired.items():
        row = existing.pop(user_id, None)
        if row is None:
            db.add(
                ProjectMember(
                    project_id=project.id,
                    user_id=user_id,
                    role=role,
                )
            )
        else:
            row.role = role
    for row in existing.values():
        db.delete(row)


def create_project(
    db: Session, current: User, payload: ProjectCreate
) -> Project:
    project = Project(
        owner_id=current.id,
        title=payload.title,
        project_type=payload.project_type,
        summary=payload.summary,
        description=payload.description,
        start_date=payload.start_date,
        end_date=payload.end_date,
        estimated_budget=payload.estimated_budget,
        status=ProjectStatus.DRAFT,
    )
    db.add(project)
    db.flush()
    _replace_members(db, project, payload.members)
    db.add(
        ProjectApprovalEvent(
            project_id=project.id,
            action="created",
            operator_id=current.id,
            note="项目草稿已创建",
        )
    )
    db.commit()
    db.refresh(project)
    return project


def update_project(
    db: Session,
    current: User,
    project: Project,
    payload: ProjectUpdate,
) -> Project:
    if not is_owner(project, current):
        raise BusinessError("只有项目负责人可以修改项目", code=40330, http_status=403)
    if project.status not in {ProjectStatus.DRAFT, ProjectStatus.REJECTED}:
        raise BusinessError("只有草稿或退回项目可以修改基本信息", code=40031)
    changes = payload.model_dump(exclude_unset=True)
    members = changes.pop("members", None)
    start = changes.get("start_date", project.start_date)
    end = changes.get("end_date", project.end_date)
    if end < start:
        raise BusinessError("结束日期不能早于开始日期", code=40032)
    for key, value in changes.items():
        if value is not None:
            setattr(project, key, value)
    if members is not None:
        _replace_members(db, project, payload.members or [])
    project.updated_at = utcnow()
    db.commit()
    db.refresh(project)
    return project


def submit_project(db: Session, current: User, project: Project) -> Project:
    if not is_owner(project, current):
        raise BusinessError("只有项目负责人可以申报", code=40331, http_status=403)
    if project.status not in {ProjectStatus.DRAFT, ProjectStatus.REJECTED}:
        raise BusinessError("当前状态不能重复申报", code=40033)
    document_count = int(
        db.scalar(
            select(func.count())
            .select_from(Document)
            .where(Document.project_id == project.id)
        )
        or 0
    )
    if document_count == 0:
        raise BusinessError("申报项目前至少上传一份项目文档", code=40034)
    project.status = ProjectStatus.PENDING
    project.submitted_at = utcnow()
    project.review_note = None
    project.reviewer_id = None
    project.reviewed_at = None
    project.updated_at = project.submitted_at
    db.add(
        ProjectApprovalEvent(
            project_id=project.id,
            action="submitted",
            operator_id=current.id,
            note="项目已提交审批",
        )
    )
    db.commit()
    db.refresh(project)
    return project


def review_project(
    db: Session,
    reviewer: User,
    project: Project,
    decision: str,
    note: str | None,
) -> Project:
    if project.status != ProjectStatus.PENDING:
        raise BusinessError("只有待审批项目可以处理", code=40035)
    if decision == "reject" and not note:
        raise BusinessError("否决项目时必须填写审批意见", code=40036)
    target = (
        ProjectStatus.APPROVED
        if decision == "approve"
        else ProjectStatus.REJECTED
    )
    project.status = target
    project.review_note = note
    project.reviewer_id = reviewer.id
    project.reviewed_at = utcnow()
    project.updated_at = project.reviewed_at
    action = "approved" if target == ProjectStatus.APPROVED else "rejected"
    label = "已批准" if target == ProjectStatus.APPROVED else "已否决"
    db.add(
        ProjectApprovalEvent(
            project_id=project.id,
            action=action,
            operator_id=reviewer.id,
            note=note,
        )
    )
    db.add(
        Notification(
            user_id=project.owner_id,
            title="项目申报审批结果",
            content=f"「{project.title}」{label}",
        )
    )
    db.commit()
    db.refresh(project)
    return project


def add_progress(
    db: Session,
    current: User,
    project: Project,
    payload: ProjectProgressCreate,
) -> ProjectProgress:
    if project.status != ProjectStatus.APPROVED:
        raise BusinessError("项目批准后才能发布进展", code=40037)
    if not is_owner(project, current) and not is_member(
        db, project.id, current.id
    ):
        raise BusinessError("只有项目成员可以发布进展", code=40332, http_status=403)
    progress = ProjectProgress(
        project_id=project.id,
        author_id=current.id,
        title=payload.title,
        content=payload.content,
        progress_percent=payload.progress_percent,
    )
    project.updated_at = utcnow()
    db.add(progress)
    db.commit()
    db.refresh(progress)
    return progress


def list_projects(
    db: Session,
    current: User,
    *,
    scope: str,
    keyword: str | None,
    project_type: str | None,
    skip: int,
    limit: int,
) -> tuple[list[dict], int]:
    filters = []
    if scope == "home":
        filters.append(Project.status == ProjectStatus.APPROVED)
    elif scope == "my":
        member_projects = select(ProjectMember.project_id).where(
            ProjectMember.user_id == current.id
        )
        filters.append(
            or_(
                Project.owner_id == current.id,
                Project.id.in_(member_projects),
            )
        )
    elif scope == "review":
        if not can_review(db, current):
            raise BusinessError("没有项目审批权限", code=40333, http_status=403)
        filters.append(
            Project.status.in_(
                {ProjectStatus.PENDING, ProjectStatus.APPROVED, ProjectStatus.REJECTED}
            )
        )
    elif scope != "all":
        raise BusinessError("未知项目列表范围", code=40038)
    if keyword:
        pattern = f"%{keyword.strip()}%"
        filters.append(
            or_(
                Project.title.ilike(pattern),
                Project.summary.ilike(pattern),
                Project.description.ilike(pattern),
            )
        )
    if project_type:
        filters.append(Project.project_type == project_type)
    statement = select(Project).where(*filters)
    total = int(
        db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    )
    projects = list(
        db.scalars(
            statement.order_by(
                Project.updated_at.desc(), Project.id.desc()
            ).offset(skip).limit(limit)
        ).all()
    )
    if scope == "all":
        projects = [project for project in projects if can_view(db, project, current)]
    return [project_summary(db, project) for project in projects], total
