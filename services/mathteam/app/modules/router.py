"""Module catalog for the independent workspace."""
from fastapi import APIRouter
from sqlalchemy import func, select

from app.access.service import permission_keys_for_user
from app.api.deps import DB, CurrentUser
from app.assessments.models import Assessment, AssessmentStatus
from app.funding.models import FundingRequest, FundingStatus
from app.models.recruitment import Recruitment, RecruitmentStatus
from app.models.team import Team
from app.projects.models import Project, ProjectStatus
from app.documents.models import Document

router = APIRouter(prefix="/workspace", tags=["工作台"])


@router.get("/modules", summary="获取独立业务模块与当前用户访问权限")
def modules(current: CurrentUser, db: DB) -> list[dict]:
    granted = permission_keys_for_user(db, current)
    team_count = int(
        db.scalar(select(func.count()).select_from(Team)) or 0
    )
    open_recruitments = int(
        db.scalar(
            select(func.count())
            .select_from(Recruitment)
            .where(Recruitment.status == RecruitmentStatus.OPEN)
        )
        or 0
    )
    open_assessments = int(
        db.scalar(
            select(func.count())
            .select_from(Assessment)
            .where(Assessment.status == AssessmentStatus.PUBLISHED)
        )
        or 0
    )
    pending_funding = int(
        db.scalar(
            select(func.count())
            .select_from(FundingRequest)
            .where(
                FundingRequest.status == FundingStatus.PENDING,
                (
                    FundingRequest.applicant_id == current.id
                    if "funding.approve" not in granted
                    else True
                ),
            )
        )
        or 0
    )
    approved_projects = int(
        db.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.status == ProjectStatus.APPROVED)
        )
        or 0
    )
    document_count = int(
        db.scalar(
            select(func.count())
            .select_from(Document)
            .where(Document.archived.is_(False))
        )
        or 0
    )
    definitions = [
        {
            "key": "teams",
            "name": "组队平台",
            "description": "能力画像、智能匹配、队伍招募、申请审批与团队交流。",
            "path": "/teams",
            "permissions": ["teams.view"],
            "metric_label": "已创建队伍",
            "metric_value": team_count,
            "secondary_label": "开放招募",
            "secondary_value": open_recruitments,
        },
        {
            "key": "assessments",
            "name": "线上测试",
            "description": "发布试题、在线作答、提交版本、阅卷评分与成绩排名。",
            "path": (
                "/assessments/manage"
                if "assessments.create" in granted
                else "/assessments"
            ),
            "permissions": ["assessments.view"],
            "metric_label": "已发布测试",
            "metric_value": open_assessments,
            "secondary_label": "可批阅",
            "secondary_value": 1 if "assessments.grade" in granted else 0,
        },
        {
            "key": "funding",
            "name": "资金审批",
            "description": "提交经费申请、查看审批轨迹、预算复核与审批统计。",
            "path": (
                "/funding/review"
                if "funding.approve" in granted
                else "/funding/requests"
            ),
            "permissions": ["funding.view"],
            "metric_label": "待处理申请",
            "metric_value": pending_funding,
            "secondary_label": "审批权限",
            "secondary_value": 1 if "funding.approve" in granted else 0,
        },
        {
            "key": "projects",
            "name": "项目申报",
            "description": "申报协会项目、维护成员与预算、跟踪实时进展和审批状态。",
            "path": (
                "/projects?scope=review"
                if "projects.approve" in granted
                else "/projects"
            ),
            "permissions": ["projects.view"],
            "metric_label": "进行中项目",
            "metric_value": approved_projects,
            "secondary_label": "审批权限",
            "secondary_value": 1 if "projects.approve" in granted else 0,
        },
        {
            "key": "documents",
            "name": "文档系统",
            "description": "将会议、项目和业务文档统一转换为 Markdown 后检索与下载。",
            "path": "/documents",
            "permissions": ["documents.view"],
            "metric_label": "在库文档",
            "metric_value": document_count,
            "secondary_label": "可上传",
            "secondary_value": 1 if "documents.create" in granted else 0,
        },
    ]
    return [
        {
            **definition,
            "accessible": all(
                permission in granted
                for permission in definition["permissions"]
            ),
        }
        for definition in definitions
    ]
