"""v1 版本路由汇总。

main.py 只需 include 这一个 router：
    app.include_router(api_router, prefix=settings.API_PREFIX)
版本升级时新建 v2 包，互不干扰。
"""
from fastapi import APIRouter

from app.funding.router import router as funding_router
from app.assessments.router import router as assessment_router
from app.access.router import router as access_router
from app.teams.router import router as teams_router
from app.modules.router import router as modules_router
from app.projects.router import router as projects_router
from app.documents.router import router as documents_router
from app.api.v1 import (
    admin,
    auth,
    capabilities,
    profile,
)

router = APIRouter()
router.include_router(auth.router)
router.include_router(access_router)
router.include_router(capabilities.router)
router.include_router(profile.router)
router.include_router(modules_router)
router.include_router(teams_router)
router.include_router(projects_router)
router.include_router(documents_router)
router.include_router(admin.router)
router.include_router(funding_router)
router.include_router(assessment_router)
