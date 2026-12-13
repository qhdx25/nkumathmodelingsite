"""Document conversion, indexing and permission-aware access."""
from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BusinessError
from app.documents.converter import convert_to_markdown
from app.documents.models import Document
from app.documents.schemas import MarkdownDocumentCreate, MarkdownDocumentUpdate
from app.documents.storage import document_storage
from app.models.user import User
from app.projects.models import Project


def person(user: User | None) -> dict:
    return {
        "id": user.id if user else 0,
        "username": user.username if user else "unknown",
        "real_name": user.real_name if user else None,
        "school": user.school if user else None,
        "college": user.college if user else None,
    }


def _excerpt(markdown: str, limit: int = 180) -> str:
    plain = " ".join(markdown.replace("#", " ").split())
    return plain[:limit] + ("…" if len(plain) > limit else "")


def serialize(
    db: Session, document: Document, *, include_markdown: bool = False
) -> dict:
    owner = db.get(User, document.owner_id)
    project = db.get(Project, document.project_id) if document.project_id else None
    return {
        "id": document.id,
        "title": document.title,
        "category": document.category,
        "source_type": document.source_type,
        "project_id": document.project_id,
        "project_title": project.title if project else None,
        "owner": person(owner),
        "original_name": document.original_name,
        "tags": list(document.tags or []),
        "size": document.size,
        "excerpt": _excerpt(document.markdown),
        "markdown": document.markdown if include_markdown else None,
        "download_url": f"/api/v1/documents/{document.id}/download",
        "created_at": document.created_at,
        "updated_at": document.updated_at,
    }


def ensure_source(
    db: Session,
    *,
    project_id: int | None,
    source_type: str,
) -> int | None:
    if project_id is None:
        return None
    project = db.get(Project, project_id)
    if project is None:
        raise BusinessError("关联项目不存在", code=40420, http_status=404)
    if source_type not in {"project", "meeting"}:
        raise BusinessError("关联项目的文档必须标记为项目来源", code=40023)
    return project.id


async def create_from_markdown(
    db: Session,
    current: User,
    payload: MarkdownDocumentCreate,
    *,
    original_name: str | None = None,
) -> Document:
    project_id = ensure_source(
        db,
        project_id=payload.project_id,
        source_type=payload.source_type,
    )
    stored = await document_storage.save(payload.markdown)
    document = Document(
        owner_id=current.id,
        project_id=project_id,
        title=payload.title,
        category=payload.category,
        source_type=payload.source_type,
        original_name=original_name,
        markdown=payload.markdown,
        storage_key=stored.key,
        size=stored.size,
        tags=[tag.strip() for tag in payload.tags if tag.strip()][:20],
    )
    try:
        db.add(document)
        db.commit()
        db.refresh(document)
        return document
    except Exception:
        db.rollback()
        await document_storage.delete(stored.key)
        raise


async def create_from_upload(
    db: Session,
    current: User,
    file,
    *,
    title: str | None,
    category: str,
    source_type: str,
    project_id: int | None,
    tags: list[str],
) -> Document:
    data = await file.read(settings.DOCUMENT_UPLOAD_MAX_BYTES + 1)
    filename = file.filename
    await file.close()
    if len(data) > settings.DOCUMENT_UPLOAD_MAX_BYTES:
        raise BusinessError(
            f"文档不能超过 {settings.DOCUMENT_UPLOAD_MAX_BYTES // (1024 * 1024)} MB",
            code=41320,
            http_status=413,
        )
    default_title, markdown = convert_to_markdown(filename, data)
    payload = MarkdownDocumentCreate(
        title=(title or default_title).strip(),
        category=category,
        source_type=source_type,
        project_id=project_id,
        tags=tags,
        markdown=markdown,
    )
    return await create_from_markdown(
        db, current, payload, original_name=filename
    )


def list_documents(
    db: Session,
    *,
    keyword: str | None,
    category: str | None,
    project_id: int | None,
    tag: str | None,
    include_archived: bool,
    skip: int,
    limit: int,
) -> tuple[list[dict], int]:
    filters = []
    if category:
        filters.append(Document.category == category)
    if project_id is not None:
        filters.append(Document.project_id == project_id)
    if not include_archived:
        filters.append(Document.archived.is_(False))
    if keyword:
        pattern = f"%{keyword.strip()}%"
        filters.append(
            or_(
                Document.title.ilike(pattern),
                Document.markdown.ilike(pattern),
                Document.original_name.ilike(pattern),
            )
        )
    statement = select(Document).where(*filters)
    total = int(
        db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    )
    rows = list(
        db.scalars(
            statement.order_by(
                Document.updated_at.desc(), Document.id.desc()
            ).offset(skip).limit(limit)
        ).all()
    )
    if tag:
        rows = [row for row in rows if tag in (row.tags or [])]
    return [serialize(db, row) for row in rows], total


def get_visible_document(db: Session, document_id: int) -> Document:
    document = db.get(Document, document_id)
    if document is None:
        raise BusinessError("文档不存在", code=40421, http_status=404)
    return document


async def update_document(
    db: Session,
    current: User,
    document: Document,
    payload: MarkdownDocumentUpdate,
    *,
    can_manage: bool,
) -> Document:
    if document.owner_id != current.id and not can_manage:
        raise BusinessError("只有文档创建人或文档管理员可以修改", code=40321, http_status=403)
    changes = payload.model_dump(exclude_unset=True)
    new_key: str | None = None
    old_key = document.storage_key
    if "markdown" in changes and changes["markdown"] is not None:
        stored = await document_storage.save(changes["markdown"])
        new_key = stored.key
        document.storage_key = stored.key
        document.size = stored.size
    if "project_id" in changes:
        changes["project_id"] = ensure_source(
            db,
            project_id=changes["project_id"],
            source_type=changes.get("source_type", document.source_type),
        )
    for key, value in changes.items():
        if key == "tags" and value is not None:
            value = [tag.strip() for tag in value if tag.strip()][:20]
        if hasattr(document, key) and value is not None:
            setattr(document, key, value)
    try:
        db.commit()
        db.refresh(document)
    except Exception:
        db.rollback()
        if new_key:
            await document_storage.delete(new_key)
        raise
    if new_key and old_key != new_key:
        await document_storage.delete(old_key)
    return document


async def delete_document(
    db: Session,
    current: User,
    document: Document,
    *,
    can_manage: bool,
) -> None:
    if document.owner_id != current.id and not can_manage:
        raise BusinessError("只有文档创建人或文档管理员可以删除", code=40322, http_status=403)
    key = document.storage_key
    db.delete(document)
    db.commit()
    await document_storage.delete(key)
