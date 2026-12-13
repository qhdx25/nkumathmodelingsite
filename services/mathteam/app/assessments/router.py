"""线上测试、提交下载与教师阅卷 REST API。"""
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.api.deps import (
    CurrentUser,
    DB,
    require_permission,
)
from app.assessments import service
from app.assessments.models import (
    Assessment,
    AssessmentFile,
    AssessmentFileKind,
    AssessmentStatus,
    Submission,
    SubmissionFile,
    SubmissionVersion,
)
from app.assessments.schemas import (
    AssessmentCreate,
    AssessmentFileOut,
    AssessmentOut,
    AssessmentResultOut,
    AssessmentStatsOut,
    AssessmentUpdate,
    GradeOut,
    GradePayload,
    SubmissionDetailOut,
    SubmissionOut,
    TeacherSubmissionOut,
)
from app.models.user import User
from app.access.service import has_permission

router = APIRouter(prefix="/assessments", tags=["线上测试"])
TeacherUser = Annotated[User, Depends(require_permission("assessments.grade"))]
ManagerUser = Annotated[User, Depends(require_permission("assessments.create"))]
ParticipantUser = Annotated[
    User,
    Depends(
        require_permission(
            "assessments.view",
            "assessments.take",
            require_all=True,
        )
    ),
]


def _stream_file(
    storage_key: str,
    filename: str,
    mime_type: str,
    size: int,
) -> StreamingResponse:
    response = StreamingResponse(
        service.assessment_storage.iter_chunks(storage_key),
        media_type=mime_type or "application/octet-stream",
    )
    response.headers["Content-Disposition"] = (
        f"attachment; filename*=UTF-8''{quote(filename)}"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Content-Length"] = str(size)
    return response


@router.get(
    "/files/{file_id}/download",
    summary="下载试题或补充附件",
    response_class=StreamingResponse,
)
async def download_assessment_file(
    file_id: int, current: CurrentUser, db: DB
) -> StreamingResponse:
    file = db.get(AssessmentFile, file_id)
    if file is None:
        raise HTTPException(status_code=404, detail="测试文件不存在")
    assessment = service.get_assessment(db, file.assessment_id)
    can_manage = (
        has_permission(db, current, "assessments.grade")
        or has_permission(db, current, "assessments.create")
    )
    if can_manage:
        service.ensure_teacher_can_manage(
            db, current, assessment, allow_grading=True
        )
    else:
        service.get_participant_assessment(db, assessment.id, current)
        if not service.is_open(assessment):
            raise HTTPException(status_code=403, detail="当前不在测试开放时间内")
    if not await service.assessment_storage.exists(file.storage_key):
        raise HTTPException(status_code=404, detail="测试文件已丢失")
    return _stream_file(
        file.storage_key,
        file.original_name,
        file.mime_type,
        file.size,
    )


@router.get(
    "/submission-files/{file_id}/download",
    summary="下载作答文件",
    response_class=StreamingResponse,
)
async def download_submission_file(
    file_id: int, current: CurrentUser, db: DB
) -> StreamingResponse:
    file = db.get(SubmissionFile, file_id)
    if file is None:
        raise HTTPException(status_code=404, detail="作答文件不存在")
    version = db.get(SubmissionVersion, file.version_id)
    submission = db.get(Submission, version.submission_id) if version else None
    if submission is None:
        raise HTTPException(status_code=404, detail="提交记录不存在")
    can_manage = (
        has_permission(db, current, "assessments.grade")
        or has_permission(db, current, "assessments.create")
    )
    if can_manage:
        assessment = service.get_assessment(db, submission.assessment_id)
        service.ensure_teacher_can_manage(
            db, current, assessment, allow_grading=True
        )
    elif submission.user_id != current.id:
        raise HTTPException(status_code=403, detail="无权下载该作答文件")
    if not await service.assessment_storage.exists(file.storage_key):
        raise HTTPException(status_code=404, detail="作答文件已丢失")
    return _stream_file(
        file.storage_key,
        file.original_name,
        file.mime_type,
        file.size,
    )


@router.get(
    "/results",
    response_model=list[AssessmentResultOut],
    summary="查询已批阅成绩与排名",
)
def my_results(current: ParticipantUser, db: DB) -> list[dict]:
    return service.participant_results(db, current)


@router.get(
    "/manage",
    response_model=list[AssessmentOut],
    summary="教师查看自己的测试",
)
def teacher_assessments(
    current: ManagerUser,
    db: DB,
    keyword: Annotated[str | None, Query(max_length=160)] = None,
    assessment_status: Annotated[
        AssessmentStatus | None, Query(alias="status")
    ] = None,
) -> list[dict]:
    return service.list_teacher_assessments(
        db,
        current,
        keyword=keyword,
        status=assessment_status,
    )


@router.get(
    "/submissions/{submission_id}",
    response_model=SubmissionDetailOut,
    summary="教师查看单份提交的全部版本",
)
def teacher_submission_detail(
    submission_id: int, current: TeacherUser, db: DB
) -> dict:
    return service.get_submission_detail(db, current, submission_id)


@router.post(
    "/submissions/{submission_id}/grade",
    response_model=GradeOut,
    summary="教师批阅最新提交版本",
)
def grade_submission(
    submission_id: int,
    payload: GradePayload,
    current: TeacherUser,
    db: DB,
) -> dict:
    return service.grade_submission(
        db,
        current,
        submission_id,
        payload.score,
        payload.comment,
    )


@router.get(
    "",
    response_model=list[AssessmentOut],
    summary="非教师查看线上测试列表",
)
def participant_assessments(
    current: ParticipantUser,
    db: DB,
    keyword: Annotated[str | None, Query(max_length=160)] = None,
    phase: Annotated[
        str | None,
        Query(pattern="^(draft|upcoming|open|ended|closed)$"),
    ] = None,
) -> list[dict]:
    return service.list_participant_assessments(
        db, current, keyword=keyword, phase=phase
    )


@router.post(
    "",
    response_model=AssessmentOut,
    status_code=201,
    summary="教师创建测试草稿",
)
def create_assessment(
    payload: AssessmentCreate, current: ManagerUser, db: DB
) -> dict:
    return service.create_assessment(db, current, payload)


@router.get(
    "/{assessment_id}",
    response_model=AssessmentOut,
    summary="查看测试详情",
)
def assessment_detail(
    assessment_id: int, current: CurrentUser, db: DB
) -> dict:
    is_manager = (
        has_permission(db, current, "assessments.create")
        or has_permission(db, current, "assessments.grade")
    )
    if is_manager:
        assessment = service.get_manageable_assessment(
            db, assessment_id, current, allow_grading=True
        )
        return service.serialize_assessment(db, assessment, current)
    return service.get_participant_assessment(db, assessment_id, current)


@router.patch(
    "/{assessment_id}",
    response_model=AssessmentOut,
    summary="教师编辑测试草稿",
)
def update_assessment(
    assessment_id: int,
    payload: AssessmentUpdate,
    current: ManagerUser,
    db: DB,
) -> dict:
    return service.update_assessment(db, current, assessment_id, payload)


@router.post(
    "/{assessment_id}/files",
    response_model=AssessmentFileOut,
    status_code=201,
    summary="教师上传试题或 ZIP 补充附件",
)
async def upload_assessment_file(
    assessment_id: int,
    kind: Annotated[AssessmentFileKind, Query()],
    current: ManagerUser,
    db: DB,
    file: UploadFile = File(...),
) -> dict:
    saved = await service.add_assessment_file(
        db, current, assessment_id, kind, file
    )
    return service._serialize_assessment_file(saved)


@router.delete(
    "/{assessment_id}/files/{file_id}",
    summary="教师删除草稿中的测试文件",
)
async def delete_assessment_file(
    assessment_id: int,
    file_id: int,
    current: ManagerUser,
    db: DB,
) -> dict:
    await service.delete_assessment_file(
        db, current, assessment_id, file_id
    )
    return {"message": "测试文件已删除"}


@router.post(
    "/{assessment_id}/publish",
    response_model=AssessmentOut,
    summary="发布测试",
)
def publish_assessment(
    assessment_id: int, current: ManagerUser, db: DB
) -> dict:
    return service.publish_assessment(db, current, assessment_id)


@router.post(
    "/{assessment_id}/close",
    response_model=AssessmentOut,
    summary="关闭测试",
)
def close_assessment(
    assessment_id: int, current: ManagerUser, db: DB
) -> dict:
    return service.close_assessment(db, current, assessment_id)


@router.post(
    "/{assessment_id}/submissions",
    response_model=SubmissionOut,
    status_code=201,
    summary="提交或更新作答，生成新版本",
)
async def submit_assessment(
    assessment_id: int,
    current: ParticipantUser,
    db: DB,
    files: Annotated[list[UploadFile], File(...)],
) -> dict:
    return await service.submit_assessment(
        db, current, assessment_id, files
    )


@router.get(
    "/{assessment_id}/my-submission",
    response_model=SubmissionOut | None,
    summary="查看本人最新提交",
)
def my_submission(
    assessment_id: int, current: ParticipantUser, db: DB
) -> dict | None:
    return service.get_my_submission(db, current, assessment_id)


@router.get(
    "/{assessment_id}/submissions",
    response_model=list[TeacherSubmissionOut],
    summary="教师查看作答情况",
)
def teacher_submissions(
    assessment_id: int, current: TeacherUser, db: DB
) -> list[dict]:
    return service.list_teacher_submissions(db, current, assessment_id)


@router.get(
    "/{assessment_id}/stats",
    response_model=AssessmentStatsOut,
    summary="教师查看测试提交与批阅统计",
)
def assessment_stats(
    assessment_id: int, current: TeacherUser, db: DB
) -> dict:
    return service.assessment_stats(db, current, assessment_id)
