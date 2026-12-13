"""资金审批 REST API。"""
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import CurrentUser, DB, require_permission
from app.funding.models import FundingStatus
from app.funding.schemas import (
    FundingRequestCreate,
    FundingRequestDetail,
    FundingReviewPayload,
    FundingStats,
)
from app.funding import service
from app.models.user import User
from app.schemas.common import Page

router = APIRouter(prefix="/funding", tags=["资金审批"])
Approver = Annotated[User, Depends(require_permission("funding.approve"))]
FundingViewer = Annotated[User, Depends(require_permission("funding.view"))]
FundingCreator = Annotated[User, Depends(require_permission("funding.create"))]


@router.post(
    "/requests",
    response_model=FundingRequestDetail,
    status_code=status.HTTP_201_CREATED,
    summary="提交资金申请",
)
def submit_request(
    payload: FundingRequestCreate, current: FundingCreator, db: DB
) -> dict:
    return service.submit(db, current, payload)


@router.get(
    "/requests/mine",
    response_model=list[FundingRequestDetail],
    summary="查看我的资金申请",
)
def my_requests(
    current: FundingViewer,
    db: DB,
    request_status: Annotated[FundingStatus | None, Query(alias="status")] = None,
) -> list[dict]:
    return service.list_mine(db, current, request_status)


@router.get(
    "/admin/requests",
    response_model=Page[FundingRequestDetail],
    summary="管理员查看资金申请队列",
)
def admin_requests(
    current: Approver,
    db: DB,
    request_status: Annotated[FundingStatus | None, Query(alias="status")] = None,
    category: Annotated[str | None, Query(max_length=30)] = None,
    keyword: Annotated[str | None, Query(max_length=120)] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[FundingRequestDetail]:
    items, total = service.list_admin(
        db,
        status=request_status,
        category=category,
        keyword=keyword,
        skip=skip,
        limit=limit,
    )
    return Page(items=items, total=total, skip=skip, limit=limit)


@router.get(
    "/admin/stats",
    response_model=FundingStats,
    summary="管理员查看资金审批统计",
)
def funding_stats(current: Approver, db: DB) -> dict:
    return service.stats(db)


@router.get(
    "/requests/{request_id}",
    response_model=FundingRequestDetail,
    summary="查看资金申请详情与进度",
)
def request_detail(
    request_id: int, current: FundingViewer, db: DB
) -> dict:
    return service.get_detail(db, current, request_id)


@router.post(
    "/requests/{request_id}/review",
    response_model=FundingRequestDetail,
    summary="管理员审批资金申请",
)
def review_request(
    request_id: int,
    payload: FundingReviewPayload,
    current: Approver,
    db: DB,
) -> dict:
    return service.review(
        db,
        current,
        request_id,
        payload.decision,
        payload.review_note,
    )
