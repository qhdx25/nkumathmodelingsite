"""Markdown document REST API."""
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile

from app.access.service import has_permission
from app.api.deps import DB, CurrentUser, require_permission
from app.documents import service
from app.documents.models import Document
from app.documents.schemas import (
    DocumentOut,
    MarkdownDocumentCreate,
    MarkdownDocumentUpdate,
)
from app.models.user import User
from app.schemas.common import Page

router = APIRouter(prefix="/documents", tags=["文档系统"])
DocumentViewer = Annotated[User, Depends(require_permission("documents.view"))]
DocumentCreator = Annotated[User, Depends(require_permission("documents.create"))]


@router.get("", response_model=Page[DocumentOut], summary="结构化检索文档")
def search_documents(
    current: DocumentViewer,
    db: DB,
    keyword: Annotated[str | None, Query(max_length=200)] = None,
    category: Annotated[str | None, Query(max_length=40)] = None,
    project_id: Annotated[int | None, Query(ge=1)] = None,
    tag: Annotated[str | None, Query(max_length=60)] = None,
    include_archived: bool = False,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[DocumentOut]:
    items, total = service.list_documents(
        db,
        keyword=keyword,
        category=category,
        project_id=project_id,
        tag=tag,
        include_archived=include_archived,
        skip=skip,
        limit=limit,
    )
    return Page(items=items, total=total, skip=skip, limit=limit)


@router.get("/{document_id}", response_model=DocumentOut, summary="在线预览 Markdown 文档")
def document_detail(
    document_id: int,
    current: DocumentViewer,
    db: DB,
) -> dict:
    document = service.get_visible_document(db, document_id)
    return service.serialize(db, document, include_markdown=True)


@router.get("/{document_id}/download", summary="下载 Markdown 文档")
def download_document(
    document_id: int,
    current: DocumentViewer,
    db: DB,
) -> Response:
    document = service.get_visible_document(db, document_id)
    filename = f"{document.title}.md"
    return Response(
        content=document.markdown.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": (
                f"attachment; filename*=UTF-8''{quote(filename)}"
            ),
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post(
    "/upload",
    response_model=DocumentOut,
    status_code=201,
    summary="上传文档并转换为 Markdown",
)
async def upload_document(
    current: DocumentCreator,
    db: DB,
    file: UploadFile = File(...),
    title: Annotated[str | None, Form(max_length=200)] = None,
    category: Annotated[str, Form(max_length=40)] = "other",
    source_type: Annotated[str, Form(max_length=40)] = "general",
    project_id: Annotated[int | None, Form(ge=1)] = None,
    tags: Annotated[str, Form(max_length=500)] = "",
) -> dict:
    document = await service.create_from_upload(
        db,
        current,
        file,
        title=title,
        category=category,
        source_type=source_type,
        project_id=project_id,
        tags=[tag.strip() for tag in tags.split(",") if tag.strip()],
    )
    return service.serialize(db, document, include_markdown=True)


@router.post(
    "/markdown",
    response_model=DocumentOut,
    status_code=201,
    summary="直接创建 Markdown 文档",
)
async def create_markdown_document(
    payload: MarkdownDocumentCreate,
    current: DocumentCreator,
    db: DB,
) -> dict:
    document = await service.create_from_markdown(db, current, payload)
    return service.serialize(db, document, include_markdown=True)


@router.patch(
    "/{document_id}",
    response_model=DocumentOut,
    summary="修改 Markdown 文档",
)
async def update_document(
    document_id: int,
    payload: MarkdownDocumentUpdate,
    current: DocumentCreator,
    db: DB,
) -> dict:
    document = service.get_visible_document(db, document_id)
    updated = await service.update_document(
        db,
        current,
        document,
        payload,
        can_manage=has_permission(db, current, "documents.manage"),
    )
    return service.serialize(db, updated, include_markdown=True)


@router.delete("/{document_id}", summary="删除文档")
async def delete_document(
    document_id: int,
    current: DocumentCreator,
    db: DB,
) -> dict:
    document: Document = service.get_visible_document(db, document_id)
    await service.delete_document(
        db,
        current,
        document,
        can_manage=has_permission(db, current, "documents.manage"),
    )
    return {"message": "文档已删除"}
