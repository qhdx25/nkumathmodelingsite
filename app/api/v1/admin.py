"""后台管理接口（教程第 11 章，设计说明书 2.8 节）。

权限范围：
- 管理员：统一拥有全部数据查看、账号管理、招募管理和 CSV 导出权限。
关键管理操作都会写 AdminLog 留痕。
"""
import csv
import io
from datetime import datetime, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import func, select

from app.api.deps import DB, Paging, require_admin
from app.core.security import hash_password
from app.models.admin_log import AdminLog
from app.models.application import Application
from app.models.capability import Capability
from app.models.message import Message
from app.models.profile import UserProfile, UserSkill
from app.models.recruitment import Recruitment
from app.models.team import Team, TeamMember
from app.models.user import User, UserRole, UserStatus
from app.schemas.common import Page
from app.schemas.user import TeacherCreate, UserOut
from app.services.team import team_member_count
from app.services.team_score import compute_team_score

router = APIRouter(prefix="/admin", tags=["后台管理"])

def _log(db, admin_id: int, action: str, target_type: str, target_id: int, detail: str) -> None:
    db.add(
        AdminLog(
            admin_id=admin_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
        )
    )


@router.get("/users", response_model=Page[UserOut], summary="用户列表")
def list_users(
    db: DB,
    paging: Paging,
    admin=Depends(require_admin),
) -> dict:
    stmt = select(User)
    total = len(db.scalars(stmt).all())
    users = db.scalars(stmt.offset(paging[0]).limit(paging[1])).all()
    return {"items": users, "total": total, "skip": paging[0], "limit": paging[1]}


@router.post(
    "/users/teachers",
    response_model=UserOut,
    status_code=201,
    summary="创建指导教师账号",
)
def create_teacher(
    payload: TeacherCreate,
    db: DB,
    admin=Depends(require_admin),
) -> User:
    """创建教师时默认同时开启管理权限，之后仍可单独撤销管理权限。"""
    username = payload.username.strip()
    exists = db.scalar(
        select(User).where(
            (User.username == username) | (User.email == payload.email)
        )
    )
    if exists:
        raise HTTPException(status_code=409, detail="用户名或邮箱已被占用")
    teacher = User(
        username=username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        real_name=payload.real_name.strip(),
        school=payload.school.strip(),
        college=(payload.college or "").strip() or None,
        phone=payload.phone,
        role=UserRole.TEACHER,
        is_admin=True,
    )
    db.add(teacher)
    db.flush()
    _log(
        db,
        admin.id,
        "create_teacher",
        "user",
        teacher.id,
        f"username={teacher.username}",
    )
    db.commit()
    db.refresh(teacher)
    return teacher


@router.patch("/users/{user_id}/status", response_model=UserOut, summary="启停账号")
def set_user_status(
    user_id: int,
    status: UserStatus,
    db: DB,
    admin=Depends(require_admin),
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == admin.id and status == UserStatus.DISABLED:
        raise HTTPException(status_code=400, detail="不能停用当前账号")
    user.status = status
    _log(db, admin.id, "set_user_status", "user", user.id, f"status={status.value}")
    db.commit()
    db.refresh(user)
    return user


@router.get("/teams", response_model=list[dict], summary="全部团队")
def list_all_teams(
    db: DB,
    admin=Depends(require_admin),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
) -> list[dict]:
    teams = db.scalars(select(Team).offset(skip).limit(limit)).all()
    result = []
    for team in teams:
        creator = db.get(User, team.created_by)
        score = compute_team_score(db, team)
        result.append(
            {
                "id": team.id,
                "name": team.name,
                "status": team.status.value,
                "max_size": team.max_size,
                "member_count": team_member_count(db, team.id),
                "competition_track": team.competition_track,
                "creator_name": (
                    creator.real_name or creator.username if creator else "—"
                ),
                "school": creator.school if creator else None,
                "composite_score": score["composite_score"],
                "score_grade": score["score_grade"],
            }
        )
    return result


@router.get("/recruitments", response_model=list[dict], summary="全部招募信息")
def list_all_recruitments(
    db: DB, admin=Depends(require_admin), skip: int = 0, limit: int = 50
) -> list[dict]:
    recs = db.scalars(select(Recruitment).offset(skip).limit(limit)).all()
    return [
        {"id": r.id, "title": r.title, "status": r.status.value, "team_id": r.team_id}
        for r in recs
    ]


@router.delete("/recruitments/{recruitment_id}", summary="下架违规招募")
def remove_recruitment(
    recruitment_id: int, db: DB, admin=Depends(require_admin)
) -> dict:
    rec = db.get(Recruitment, recruitment_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="招募信息不存在")
    _log(db, admin.id, "delete_recruitment", "recruitment", rec.id, rec.title)
    db.delete(rec)
    db.commit()
    return {"message": "已删除"}


@router.get("/stats", summary="运营数据统计")
def admin_stats(db: DB, admin=Depends(require_admin)) -> dict:
    """一次发出多条 COUNT 查询；真实项目里可按天缓存结果。"""
    def count(stmt) -> int:
        return int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)

    return {
        "users": count(select(User)),
        "teams": count(select(Team)),
        "capabilities": count(select(Capability)),
        "recruitments": count(select(Recruitment)),
        "applications": count(select(Application)),
        "messages": count(select(Message)),
        "admin_logs": count(select(AdminLog)),
    }


@router.patch(
    "/users/{user_id}/admin",
    response_model=UserOut,
    summary="设置或取消管理员身份",
)
def set_admin_role(
    user_id: int,
    db: DB,
    admin=Depends(require_admin),
    enable: bool = Query(True),
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="不能修改当前账号的身份")
    user.is_admin = enable
    _log(
        db,
        admin.id,
        "set_admin",
        "user",
        user.id,
        f"enabled={enable}",
    )
    db.commit()
    db.refresh(user)
    return user


def _csv_cell(value: object) -> str:
    """避免导出的文本被表格软件当作公式执行。"""
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@")):
        return f"'{text}"
    return text


@router.get("/export", summary="一键导出组队、评分与画像表格")
def export_admin_table(
    db: DB,
    admin=Depends(require_admin),
) -> Response:
    users = list(db.scalars(select(User).order_by(User.id)).all())
    profiles = {
        profile.user_id: profile
        for profile in db.scalars(select(UserProfile)).all()
    }
    skills: dict[int, list[str]] = {}
    for user_id, name, level in db.execute(
        select(UserSkill.user_id, Capability.name, UserSkill.level).join(
            Capability, Capability.id == UserSkill.capability_id
        )
    ).all():
        skills.setdefault(user_id, []).append(f"{name}:{level}/5")

    team_rows = db.execute(
        select(TeamMember.user_id, Team).join(
            Team, Team.id == TeamMember.team_id
        )
    ).all()
    team_by_user = {user_id: team for user_id, team in team_rows}
    score_cache: dict[int, dict] = {}

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "用户名",
            "姓名",
            "学号",
            "学院",
            "学校",
            "电话",
            "邮箱",
            "QQ",
            "微信",
            "GitHub",
            "身份",
            "管理员权限",
            "团队",
            "团队状态",
            "团队人数",
            "团队综合评分",
            "评分等级",
            "能力图谱",
            "项目经历",
            "竞赛与奖项",
            "简历",
        ]
    )
    for user in users:
        profile = profiles.get(user.id)
        team = team_by_user.get(user.id)
        score = None
        if team is not None:
            if team.id not in score_cache:
                score_cache[team.id] = compute_team_score(db, team)
            score = score_cache[team.id]
        competitions = profile.competitions if profile else []
        projects = profile.projects if profile else []
        row = [
            user.id,
            user.username,
            user.real_name,
            user.student_number,
            user.college,
            user.school,
            user.phone,
            user.email,
            user.qq,
            user.wechat,
            user.github,
            {
                UserRole.STUDENT: "学生",
                UserRole.LEADER: "队长",
                UserRole.TEACHER: "指导教师",
            }[user.role],
            "是" if user.is_admin else "否",
            team.name if team else "",
            team.status.value if team else "",
            team_member_count(db, team.id) if team else 0,
            score["composite_score"] if score else "",
            score["score_grade"] if score else "",
            "；".join(skills.get(user.id, [])),
            "；".join(
                f"{item.get('title', '')}({item.get('role', '')})"
                for item in projects
            ),
            "；".join(
                f"{item.get('title', '')}"
                f"({item.get('award_level') or '经历'})"
                for item in competitions
            ),
            user.resume_name or "",
        ]
        writer.writerow([_csv_cell(value) for value in row])
    data = ("\ufeff" + output.getvalue()).encode("utf-8")
    _log(db, admin.id, "export_table", "admin", 0, "csv")
    db.commit()
    filename = datetime.now(timezone.utc).strftime(
        "MathTeam组队与能力信息_%Y%m%d_%H%M.csv"
    )
    return Response(
        content=data,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f"attachment; filename*=UTF-8''{quote(filename)}"
            )
        },
    )
