"""线上测试的业务规则、版本管理与序列化。"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Iterable

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.assessments.models import (
    Assessment,
    AssessmentFile,
    AssessmentFileKind,
    AssessmentGrade,
    AssessmentStatus,
    Submission,
    SubmissionFile,
    SubmissionVersion,
    utcnow,
)
from app.assessments.schemas import AssessmentCreate, AssessmentUpdate
from app.core.config import settings
from app.core.exceptions import BusinessError
from app.models.user import User
from app.access.service import has_permission
from app.services.chat import normalize_attachment_mime
from app.services.storage import LocalAttachmentStorage, safe_filename

assessment_storage = LocalAttachmentStorage(settings.ASSESSMENT_UPLOAD_DIR)

PAPER_EXTENSIONS = {".pdf", ".doc", ".docx", ".png", ".jpg", ".jpeg", ".webp"}
PAPER_MIME_TYPES = {
    ".pdf": {"application/pdf"},
    ".doc": {"application/msword"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    },
    ".png": {"image/png"},
    ".jpg": {"image/jpeg"},
    ".jpeg": {"image/jpeg"},
    ".webp": {"image/webp"},
}


def as_utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def current_utc() -> datetime:
    return utcnow()


def serialize_datetime(value: datetime | None) -> datetime | None:
    """给 SQLite 读出的无时区时间补上 UTC 标记，前端才能正确转换本地时间。"""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def ensure_teacher_can_manage(
    db: Session,
    current: User,
    assessment: Assessment,
    *,
    allow_grading: bool = False,
) -> None:
    """Enforce ownership first and dynamic system/grading overrides second."""
    if assessment.created_by == current.id:
        return
    if has_permission(db, current, "permissions.manage"):
        return
    if allow_grading and has_permission(db, current, "assessments.grade"):
        return
    raise BusinessError("只能管理自己发布的测试", code=40302, http_status=403)


def get_assessment(db: Session, assessment_id: int) -> Assessment:
    assessment = db.get(Assessment, assessment_id)
    if assessment is None:
        raise BusinessError("测试不存在", code=40401, http_status=404)
    return assessment


def get_manageable_assessment(
    db: Session,
    assessment_id: int,
    current: User,
    *,
    allow_grading: bool = False,
) -> Assessment:
    assessment = get_assessment(db, assessment_id)
    ensure_teacher_can_manage(
        db,
        current,
        assessment,
        allow_grading=allow_grading,
    )
    return assessment


def phase_for(assessment: Assessment, now: datetime | None = None) -> str:
    if assessment.status == AssessmentStatus.DRAFT:
        return "draft"
    if assessment.status == AssessmentStatus.CLOSED:
        return "closed"
    now = now or current_utc()
    if now < assessment.start_at:
        return "upcoming"
    if now <= assessment.end_at:
        return "open"
    return "ended"


def is_open(assessment: Assessment, now: datetime | None = None) -> bool:
    return phase_for(assessment, now) == "open"


def _assessment_files(db: Session, assessment_id: int) -> list[AssessmentFile]:
    return list(
        db.scalars(
            select(AssessmentFile)
            .where(AssessmentFile.assessment_id == assessment_id)
            .order_by(
                AssessmentFile.kind,
                AssessmentFile.created_at,
                AssessmentFile.id,
            )
        ).all()
    )


def _latest_version(db: Session, submission: Submission) -> SubmissionVersion | None:
    return db.scalar(
        select(SubmissionVersion).where(
            SubmissionVersion.submission_id == submission.id,
            SubmissionVersion.version_no == submission.latest_version,
        )
    )


def _version_files(db: Session, version_id: int) -> list[SubmissionFile]:
    return list(
        db.scalars(
            select(SubmissionFile)
            .where(SubmissionFile.version_id == version_id)
            .order_by(SubmissionFile.id)
        ).all()
    )


def _grade_for_version(
    db: Session, submission_version_id: int
) -> AssessmentGrade | None:
    return db.scalar(
        select(AssessmentGrade).where(
            AssessmentGrade.submission_version_id == submission_version_id
        )
    )


def _serialize_grade(db: Session, grade: AssessmentGrade | None) -> dict | None:
    if grade is None:
        return None
    grader = db.get(User, grade.grader_id)
    return {
        "score": float(grade.score),
        "comment": grade.comment,
        "grader": grader,
        "graded_at": serialize_datetime(grade.graded_at),
    }


def _serialize_assessment_file(file: AssessmentFile) -> dict:
    return {
        "id": file.id,
        "kind": file.kind,
        "name": file.original_name,
        "mime_type": file.mime_type,
        "size": file.size,
        "download_url": (
            f"{settings.API_PREFIX}/assessments/files/{file.id}/download"
        ),
        "created_at": serialize_datetime(file.created_at),
    }


def _serialize_submission_file(file: SubmissionFile) -> dict:
    return {
        "id": file.id,
        "name": file.original_name,
        "mime_type": file.mime_type,
        "size": file.size,
        "download_url": (
            f"{settings.API_PREFIX}/assessments/submission-files/"
            f"{file.id}/download"
        ),
    }


def serialize_submission(db: Session, submission: Submission) -> dict:
    version = _latest_version(db, submission)
    if version is None:
        return {
            "id": submission.id,
            "assessment_id": submission.assessment_id,
            "user_id": submission.user_id,
            "latest_version": submission.latest_version,
            "submitted_at": None,
            "files": [],
            "grade": None,
            "is_graded": False,
        }
    grade = _grade_for_version(db, version.id)
    return {
        "id": submission.id,
        "assessment_id": submission.assessment_id,
        "user_id": submission.user_id,
        "latest_version": submission.latest_version,
        "submitted_at": serialize_datetime(version.submitted_at),
        "files": [
            _serialize_submission_file(file)
            for file in _version_files(db, version.id)
        ],
        "grade": _serialize_grade(db, grade),
        "is_graded": grade is not None,
    }


def _submission_for_user(
    db: Session, assessment_id: int, user_id: int
) -> Submission | None:
    return db.scalar(
        select(Submission).where(
            Submission.assessment_id == assessment_id,
            Submission.user_id == user_id,
        )
    )


def _effective_grades(db: Session, assessment_id: int) -> list[AssessmentGrade]:
    grades = list(
        db.scalars(
            select(AssessmentGrade)
            .where(AssessmentGrade.assessment_id == assessment_id)
            .order_by(AssessmentGrade.score.desc(), AssessmentGrade.graded_at)
        ).all()
    )
    effective = []
    for grade in grades:
        version = db.get(SubmissionVersion, grade.submission_version_id)
        if version is None:
            continue
        submission = db.get(Submission, version.submission_id)
        if submission is None or submission.latest_version != version.version_no:
            continue
        effective.append(grade)
    return effective


def _assessment_counts(db: Session, assessment_id: int) -> dict[str, int]:
    submissions = list(
        db.scalars(
            select(Submission).where(Submission.assessment_id == assessment_id)
        ).all()
    )
    effective = _effective_grades(db, assessment_id)
    return {
        "submission_count": len(submissions),
        "pending_count": max(0, len(submissions) - len(effective)),
        "graded_count": len(effective),
    }


def serialize_assessment(
    db: Session, assessment: Assessment, current: User
) -> dict:
    phase = phase_for(assessment)
    payload = {
        "id": assessment.id,
        "title": assessment.title,
        "description": assessment.description,
        "instructions": assessment.instructions,
        "start_at": serialize_datetime(assessment.start_at),
        "end_at": serialize_datetime(assessment.end_at),
        "max_score": assessment.max_score,
        "status": assessment.status,
        "phase": phase,
        "can_enter": phase == "open",
        "created_by": assessment.created_by,
        "creator": db.get(User, assessment.created_by),
        "files": [
            _serialize_assessment_file(file)
            for file in _assessment_files(db, assessment.id)
        ],
        "created_at": serialize_datetime(assessment.created_at),
        "published_at": serialize_datetime(assessment.published_at),
        "my_submission": None,
        "submission_count": 0,
        "pending_count": 0,
        "graded_count": 0,
    }
    is_manager = (
        has_permission(db, current, "assessments.create")
        or has_permission(db, current, "assessments.grade")
    )
    if not is_manager:
        submission = _submission_for_user(db, assessment.id, current.id)
        if submission is not None:
            payload["my_submission"] = serialize_submission(db, submission)
    else:
        payload.update(_assessment_counts(db, assessment.id))
    return payload


def list_participant_assessments(
    db: Session,
    current: User,
    *,
    keyword: str | None = None,
    phase: str | None = None,
) -> list[dict]:
    statement = select(Assessment).where(
        Assessment.status != AssessmentStatus.DRAFT
    )
    if keyword:
        pattern = f"%{keyword.strip()}%"
        statement = statement.where(
            Assessment.title.ilike(pattern)
            | Assessment.description.ilike(pattern)
        )
    assessments = db.scalars(
        statement.order_by(Assessment.start_at.desc(), Assessment.id.desc())
    ).all()
    payload = [
        serialize_assessment(db, assessment, current)
        for assessment in assessments
    ]
    if phase in {"draft", "upcoming", "open", "ended", "closed"}:
        payload = [item for item in payload if item["phase"] == phase]
    priority = {"open": 0, "upcoming": 1, "ended": 2, "closed": 3, "draft": 4}
    return sorted(
        payload,
        key=lambda item: (
            priority.get(str(item["phase"]), 9),
            -item["start_at"].timestamp(),
        ),
    )


def get_participant_assessment(
    db: Session, assessment_id: int, current: User
) -> dict:
    assessment = get_assessment(db, assessment_id)
    if assessment.status == AssessmentStatus.DRAFT:
        raise BusinessError("测试尚未发布", code=40303, http_status=403)
    return serialize_assessment(db, assessment, current)


def list_teacher_assessments(
    db: Session,
    current: User,
    *,
    keyword: str | None = None,
    status: AssessmentStatus | None = None,
) -> list[dict]:
    stmt = select(Assessment).order_by(
        Assessment.created_at.desc(), Assessment.id.desc()
    )
    can_grade = has_permission(db, current, "assessments.grade")
    if not can_grade and not has_permission(
        db, current, "permissions.manage"
    ):
        stmt = stmt.where(Assessment.created_by == current.id)
    if keyword:
        pattern = f"%{keyword.strip()}%"
        stmt = stmt.where(
            Assessment.title.ilike(pattern)
            | Assessment.description.ilike(pattern)
        )
    if status is not None:
        stmt = stmt.where(Assessment.status == status)
    return [
        serialize_assessment(db, assessment, current)
        for assessment in db.scalars(stmt).all()
    ]


def create_assessment(
    db: Session, current: User, payload: AssessmentCreate
) -> dict:
    start_at = as_utc_naive(payload.start_at)
    end_at = as_utc_naive(payload.end_at)
    if end_at <= start_at:
        raise BusinessError("测试结束时间必须晚于开始时间", code=40011)
    assessment = Assessment(
        created_by=current.id,
        title=payload.title.strip(),
        description=payload.description,
        instructions=payload.instructions,
        start_at=start_at,
        end_at=end_at,
        max_score=payload.max_score,
        status=AssessmentStatus.DRAFT,
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return serialize_assessment(db, assessment, current)


def update_assessment(
    db: Session,
    current: User,
    assessment_id: int,
    payload: AssessmentUpdate,
) -> dict:
    assessment = get_manageable_assessment(db, assessment_id, current)
    if assessment.status != AssessmentStatus.DRAFT:
        raise BusinessError("只有草稿测试可以编辑", code=40012)
    changes = payload.model_dump(exclude_unset=True)
    if "start_at" in changes and changes["start_at"] is not None:
        changes["start_at"] = as_utc_naive(changes["start_at"])
    if "end_at" in changes and changes["end_at"] is not None:
        changes["end_at"] = as_utc_naive(changes["end_at"])
    start_at = changes.get("start_at", assessment.start_at)
    end_at = changes.get("end_at", assessment.end_at)
    if end_at <= start_at:
        raise BusinessError("测试结束时间必须晚于开始时间", code=40011)
    for field, value in changes.items():
        setattr(assessment, field, value)
    db.commit()
    db.refresh(assessment)
    return serialize_assessment(db, assessment, current)


def validate_assessment_file(
    filename: str, content_type: str | None, kind: AssessmentFileKind
) -> str:
    suffix = Path(filename).suffix.lower()
    mime = normalize_attachment_mime(filename, content_type)
    if kind == AssessmentFileKind.BUNDLE:
        if suffix != ".zip" or mime not in {
            "application/zip",
            "application/x-zip-compressed",
            "application/octet-stream",
        }:
            raise BusinessError("补充附件必须是 ZIP 压缩包", code=40013)
        return "application/zip"
    if suffix not in PAPER_EXTENSIONS:
        raise BusinessError(
            "试题仅支持 PDF、DOC、DOCX 或 PNG/JPG/WEBP 图片",
            code=40013,
        )
    if mime not in PAPER_MIME_TYPES[suffix] | {"application/octet-stream"}:
        raise BusinessError("试题文件类型与扩展名不匹配", code=40013)
    return next(iter(PAPER_MIME_TYPES[suffix]))


async def add_assessment_file(
    db: Session,
    current: User,
    assessment_id: int,
    kind: AssessmentFileKind,
    upload: UploadFile,
) -> AssessmentFile:
    assessment = get_manageable_assessment(db, assessment_id, current)
    if assessment.status != AssessmentStatus.DRAFT:
        raise BusinessError("发布后不能修改测试材料", code=40012)
    filename = safe_filename(upload.filename)
    mime = validate_assessment_file(filename, upload.content_type, kind)
    stored = await assessment_storage.save(
        upload,
        original_name=filename,
        max_bytes=settings.ASSESSMENT_MATERIAL_MAX_BYTES,
    )
    file = AssessmentFile(
        assessment_id=assessment.id,
        uploaded_by=current.id,
        kind=kind,
        original_name=filename,
        storage_key=stored.key,
        mime_type=mime,
        size=stored.size,
    )
    try:
        db.add(file)
        db.commit()
        db.refresh(file)
    except Exception:
        db.rollback()
        await assessment_storage.delete(stored.key)
        raise
    return file


async def delete_assessment_file(
    db: Session, current: User, assessment_id: int, file_id: int
) -> None:
    assessment = get_manageable_assessment(db, assessment_id, current)
    if assessment.status != AssessmentStatus.DRAFT:
        raise BusinessError("发布后不能修改测试材料", code=40012)
    file = db.get(AssessmentFile, file_id)
    if file is None or file.assessment_id != assessment.id:
        raise BusinessError("测试文件不存在", code=40402, http_status=404)
    key = file.storage_key
    db.delete(file)
    db.commit()
    await assessment_storage.delete(key)


def publish_assessment(db: Session, current: User, assessment_id: int) -> dict:
    assessment = get_manageable_assessment(db, assessment_id, current)
    if assessment.status != AssessmentStatus.DRAFT:
        raise BusinessError("只有草稿测试可以发布", code=40014)
    files = _assessment_files(db, assessment.id)
    kinds = {file.kind for file in files}
    if AssessmentFileKind.PAPER not in kinds:
        raise BusinessError("发布前必须上传至少一份试题", code=40015)
    if AssessmentFileKind.BUNDLE not in kinds:
        raise BusinessError("发布前必须上传 ZIP 补充附件", code=40015)
    assessment.status = AssessmentStatus.PUBLISHED
    assessment.published_at = current_utc()
    db.commit()
    db.refresh(assessment)
    return serialize_assessment(db, assessment, current)


def close_assessment(db: Session, current: User, assessment_id: int) -> dict:
    assessment = get_manageable_assessment(db, assessment_id, current)
    if assessment.status != AssessmentStatus.PUBLISHED:
        raise BusinessError("只有已发布测试可以关闭", code=40016)
    assessment.status = AssessmentStatus.CLOSED
    db.commit()
    db.refresh(assessment)
    return serialize_assessment(db, assessment, current)


async def submit_assessment(
    db: Session,
    current: User,
    assessment_id: int,
    uploads: Iterable[UploadFile],
) -> dict:
    assessment = get_assessment(db, assessment_id)
    if not is_open(assessment):
        raise BusinessError("当前不在测试提交时间内", code=40017)
    uploads = list(uploads)
    if not uploads:
        raise BusinessError("请至少选择一个作答文件", code=40018)
    if len(uploads) > settings.ASSESSMENT_SUBMISSION_MAX_FILES:
        raise BusinessError(
            f"单次最多提交 {settings.ASSESSMENT_SUBMISSION_MAX_FILES} 个文件",
            code=40018,
        )

    stored_files: list[tuple[str, str, str, int]] = []
    try:
        for upload in uploads:
            filename = safe_filename(upload.filename)
            mime = normalize_attachment_mime(filename, upload.content_type)
            stored = await assessment_storage.save(
                upload,
                original_name=filename,
                max_bytes=settings.ASSESSMENT_SUBMISSION_MAX_BYTES,
            )
            stored_files.append(
                (stored.key, filename, mime, stored.size)
            )

        submission = db.scalar(
            select(Submission)
            .where(
                Submission.assessment_id == assessment.id,
                Submission.user_id == current.id,
            )
            .with_for_update()
        )
        if submission is None:
            submission = Submission(
                assessment_id=assessment.id,
                user_id=current.id,
                latest_version=0,
            )
            db.add(submission)
            db.flush()
        next_version = submission.latest_version + 1
        version = SubmissionVersion(
            submission_id=submission.id,
            version_no=next_version,
            submitted_at=current_utc(),
        )
        db.add(version)
        db.flush()
        for key, filename, mime, size in stored_files:
            db.add(
                SubmissionFile(
                    version_id=version.id,
                    original_name=filename,
                    storage_key=key,
                    mime_type=mime,
                    size=size,
                )
            )
        submission.latest_version = next_version
        submission.updated_at = current_utc()
        db.commit()
        db.refresh(submission)
    except Exception:
        db.rollback()
        for key, *_ in stored_files:
            await assessment_storage.delete(key)
        raise
    return serialize_submission(db, submission)


def get_my_submission(
    db: Session, current: User, assessment_id: int
) -> dict | None:
    get_assessment(db, assessment_id)
    submission = _submission_for_user(db, assessment_id, current.id)
    return serialize_submission(db, submission) if submission else None


def list_teacher_submissions(
    db: Session, current: User, assessment_id: int
) -> list[dict]:
    assessment = get_manageable_assessment(
        db, assessment_id, current, allow_grading=True
    )
    submissions = db.scalars(
        select(Submission)
        .where(Submission.assessment_id == assessment.id)
        .order_by(Submission.updated_at.desc(), Submission.id.desc())
    ).all()
    payload = []
    for submission in submissions:
        version = _latest_version(db, submission)
        if version is None:
            continue
        grade = _grade_for_version(db, version.id)
        version_count = int(
            db.scalar(
                select(func.count())
                .select_from(SubmissionVersion)
                .where(SubmissionVersion.submission_id == submission.id)
            )
            or 0
        )
        payload.append(
            {
                "submission_id": submission.id,
                "student": db.get(User, submission.user_id),
                "latest_version": submission.latest_version,
                "version_count": version_count,
                "submitted_at": serialize_datetime(version.submitted_at),
                "file_count": len(_version_files(db, version.id)),
                "is_graded": grade is not None,
                "score": float(grade.score) if grade is not None else None,
            }
        )
    return payload


def get_submission_detail(
    db: Session, current: User, submission_id: int
) -> dict:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise BusinessError("提交记录不存在", code=40403, http_status=404)
    assessment = get_manageable_assessment(
        db, submission.assessment_id, current, allow_grading=True
    )
    versions = db.scalars(
        select(SubmissionVersion)
        .where(SubmissionVersion.submission_id == submission.id)
        .order_by(SubmissionVersion.version_no.desc())
    ).all()
    result = serialize_submission(db, submission)
    result["versions"] = [
        {
            "id": version.id,
            "version_no": version.version_no,
            "submitted_at": serialize_datetime(version.submitted_at),
            "files": [
                _serialize_submission_file(file)
                for file in _version_files(db, version.id)
            ],
            "grade": _serialize_grade(
                db, _grade_for_version(db, version.id)
            ),
        }
        for version in versions
    ]
    result["assessment"] = serialize_assessment(db, assessment, current)
    return result


def grade_submission(
    db: Session,
    current: User,
    submission_id: int,
    score: float,
    comment: str | None,
) -> dict:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise BusinessError("提交记录不存在", code=40403, http_status=404)
    assessment = get_manageable_assessment(
        db, submission.assessment_id, current, allow_grading=True
    )
    if score < 0 or score > assessment.max_score:
        raise BusinessError(
            f"分数必须在 0 到 {assessment.max_score} 之间", code=40019
        )
    version = _latest_version(db, submission)
    if version is None:
        raise BusinessError("该用户尚未提交答卷", code=40020)
    cleaned = (comment or "").strip() or None
    grade = db.scalar(
        select(AssessmentGrade).where(
            AssessmentGrade.assessment_id == assessment.id,
            AssessmentGrade.user_id == submission.user_id,
        )
    )
    if grade is None:
        grade = AssessmentGrade(
            assessment_id=assessment.id,
            user_id=submission.user_id,
            submission_version_id=version.id,
            grader_id=current.id,
            score=Decimal(str(score)),
            comment=cleaned,
            graded_at=current_utc(),
        )
        db.add(grade)
    else:
        grade.submission_version_id = version.id
        grade.grader_id = current.id
        grade.score = Decimal(str(score))
        grade.comment = cleaned
        grade.graded_at = current_utc()
    db.commit()
    db.refresh(grade)
    return {
        "score": float(grade.score),
        "comment": grade.comment,
        "grader": current,
        "graded_at": serialize_datetime(grade.graded_at),
    }


def assessment_stats(
    db: Session, current: User, assessment_id: int
) -> dict:
    assessment = get_manageable_assessment(
        db, assessment_id, current, allow_grading=True
    )
    submissions = list(
        db.scalars(
            select(Submission).where(Submission.assessment_id == assessment.id)
        ).all()
    )
    effective = _effective_grades(db, assessment.id)
    scores = [float(grade.score) for grade in effective]
    version_count = int(
        db.scalar(
            select(func.count())
            .select_from(SubmissionVersion)
            .join(
                Submission,
                Submission.id == SubmissionVersion.submission_id,
            )
            .where(Submission.assessment_id == assessment.id)
        )
        or 0
    )
    return {
        "participant_count": len(submissions),
        "submitted_count": len(submissions),
        "pending_count": max(0, len(submissions) - len(effective)),
        "graded_count": len(effective),
        "submission_version_count": version_count,
        "average_score": round(sum(scores) / len(scores), 2) if scores else None,
        "highest_score": max(scores) if scores else None,
        "lowest_score": min(scores) if scores else None,
    }


def participant_results(db: Session, current: User) -> list[dict]:
    grades = db.scalars(
        select(AssessmentGrade)
        .where(AssessmentGrade.user_id == current.id)
        .order_by(AssessmentGrade.graded_at.desc())
    ).all()
    payload = []
    for grade in grades:
        assessment = db.get(Assessment, grade.assessment_id)
        version = db.get(SubmissionVersion, grade.submission_version_id)
        submission = (
            db.get(Submission, version.submission_id) if version else None
        )
        if (
            assessment is None
            or version is None
            or submission is None
            or submission.latest_version != version.version_no
        ):
            continue
        effective = _effective_grades(db, assessment.id)
        ordered_scores = [float(item.score) for item in effective]
        rank = ordered_scores.index(float(grade.score)) + 1
        payload.append(
            {
                "assessment_id": assessment.id,
                "title": assessment.title,
                "score": float(grade.score),
                "max_score": assessment.max_score,
                "rank": rank,
                "participant_count": len(effective),
                "submission_version": version.version_no,
                "comment": grade.comment,
                "graded_at": serialize_datetime(grade.graded_at),
            }
        )
    return payload
