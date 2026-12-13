"""资金审批业务服务。"""
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError
from app.funding.models import (
    FundingApprovalEvent,
    FundingRequest,
    FundingStatus,
)
from app.funding.schemas import FundingRequestCreate
from app.models.admin_log import AdminLog
from app.models.message import Notification
from app.models.user import User
from app.access.service import has_permission


def _applicant_brief(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "real_name": user.real_name,
        "school": user.school,
        "student_number": user.student_number,
        "college": user.college,
    }


def _request_dict(request: FundingRequest) -> dict:
    return {
        "id": request.id,
        "applicant_id": request.applicant_id,
        "title": request.title,
        "category": request.category,
        "amount": float(request.amount),
        "purpose": request.purpose,
        "budget_details": request.budget_details,
        "expected_date": request.expected_date,
        "status": request.status,
        "review_note": request.review_note,
        "reviewed_by": request.reviewed_by,
        "created_at": request.created_at,
        "updated_at": request.updated_at,
        "reviewed_at": request.reviewed_at,
    }


def _timeline(db: Session, request_id: int) -> list[dict]:
    rows = db.execute(
        select(FundingApprovalEvent, User)
        .join(User, User.id == FundingApprovalEvent.operator_id)
        .where(FundingApprovalEvent.request_id == request_id)
        .order_by(FundingApprovalEvent.created_at.asc(), FundingApprovalEvent.id.asc())
    ).all()
    return [
        {
            "id": event.id,
            "action": event.action,
            "operator": _applicant_brief(operator),
            "note": event.note,
            "created_at": event.created_at,
        }
        for event, operator in rows
    ]


def _detail(db: Session, request: FundingRequest) -> dict:
    applicant = db.get(User, request.applicant_id)
    if applicant is None:
        raise BusinessError("申请人账号不存在", code=40402, http_status=404)
    return {
        **_request_dict(request),
        "applicant": _applicant_brief(applicant),
        "timeline": _timeline(db, request.id),
    }


def submit(
    db: Session, current: User, payload: FundingRequestCreate
) -> dict:
    request = FundingRequest(
        applicant_id=current.id,
        title=payload.title,
        category=payload.category,
        amount=payload.amount,
        purpose=payload.purpose,
        budget_details=payload.budget_details,
        expected_date=payload.expected_date,
        status=FundingStatus.PENDING,
    )
    db.add(request)
    db.flush()
    db.add(
        FundingApprovalEvent(
            request_id=request.id,
            action="submitted",
            operator_id=current.id,
            note="资金申请已提交，等待管理员审批",
        )
    )
    db.commit()
    db.refresh(request)
    return _detail(db, request)
def list_mine(
    db: Session, current: User, status: FundingStatus | None = None
) -> list[dict]:
    statement = select(FundingRequest).where(
        FundingRequest.applicant_id == current.id
    )
    if status is not None:
        statement = statement.where(FundingRequest.status == status)
    requests = list(
        db.scalars(statement.order_by(FundingRequest.created_at.desc())).all()
    )
    return [_detail(db, request) for request in requests]


def get_detail(db: Session, current: User, request_id: int) -> dict:
    request = db.get(FundingRequest, request_id)
    if request is None:
        raise BusinessError("资金申请不存在", code=40401, http_status=404)
    if request.applicant_id != current.id and not has_permission(
        db, current, "funding.approve"
    ):
        raise BusinessError("无权查看该资金申请", code=40301, http_status=403)
    return _detail(db, request)


def list_admin(
    db: Session,
    *,
    status: FundingStatus | None,
    category: str | None,
    keyword: str | None,
    skip: int,
    limit: int,
) -> tuple[list[dict], int]:
    filters = []
    if status is not None:
        filters.append(FundingRequest.status == status)
    if category:
        filters.append(FundingRequest.category == category)
    if keyword:
        pattern = f"%{keyword.strip()}%"
        filters.append(
            or_(
                FundingRequest.title.ilike(pattern),
                FundingRequest.purpose.ilike(pattern),
                User.username.ilike(pattern),
                User.real_name.ilike(pattern),
            )
        )

    base = select(FundingRequest).join(User, User.id == FundingRequest.applicant_id)
    count_statement = (
        select(func.count())
        .select_from(FundingRequest)
        .join(User, User.id == FundingRequest.applicant_id)
        .where(*filters)
    )
    total = int(db.scalar(count_statement) or 0)
    requests = list(
        db.scalars(
            base.where(*filters)
            .order_by(FundingRequest.created_at.desc())
            .offset(skip)
            .limit(limit)
        ).all()
    )
    return [_detail(db, request) for request in requests], total


def stats(db: Session) -> dict:
    counts = dict(
        db.execute(
            select(FundingRequest.status, func.count())
            .select_from(FundingRequest)
            .group_by(FundingRequest.status)
        ).all()
    )
    approved_amount = db.scalar(
        select(func.coalesce(func.sum(FundingRequest.amount), 0)).where(
            FundingRequest.status == FundingStatus.APPROVED
        )
    )
    return {
        "total": sum(int(value) for value in counts.values()),
        "pending": int(counts.get(FundingStatus.PENDING, 0)),
        "approved": int(counts.get(FundingStatus.APPROVED, 0)),
        "rejected": int(counts.get(FundingStatus.REJECTED, 0)),
        "approved_amount": float(Decimal(approved_amount or 0)),
    }


def review(
    db: Session,
    reviewer: User,
    request_id: int,
    decision: str,
    review_note: str | None,
) -> dict:
    request = db.scalar(
        select(FundingRequest)
        .where(FundingRequest.id == request_id)
        .with_for_update()
    )
    if request is None:
        raise BusinessError("资金申请不存在", code=40401, http_status=404)
    if request.status != FundingStatus.PENDING:
        raise BusinessError("该申请已审批，不能重复处理", code=40010)
    if decision == "reject" and not review_note:
        raise BusinessError("拒绝申请时必须填写审批意见", code=40011)

    target = (
        FundingStatus.APPROVED if decision == "approve" else FundingStatus.REJECTED
    )
    request.status = target
    request.review_note = review_note
    request.reviewed_by = reviewer.id
    request.reviewed_at = datetime.now(timezone.utc)
    request.updated_at = request.reviewed_at

    action = "approved" if target == FundingStatus.APPROVED else "rejected"
    result_label = "已通过" if target == FundingStatus.APPROVED else "已拒绝"
    db.add(
        FundingApprovalEvent(
            request_id=request.id,
            action=action,
            operator_id=reviewer.id,
            note=review_note,
        )
    )
    db.add(
        Notification(
            user_id=request.applicant_id,
            title="资金申请审批结果",
            content=f"「{request.title}」{result_label}",
        )
    )
    db.add(
        AdminLog(
            admin_id=reviewer.id,
            action=f"funding_{action}",
            target_type="funding_request",
            target_id=request.id,
            detail=review_note,
        )
    )
    db.commit()
    db.refresh(request)
    return _detail(db, request)
