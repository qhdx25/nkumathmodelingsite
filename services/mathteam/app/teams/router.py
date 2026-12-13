"""Team module router.

Subrouters stay in their original files for compatible imports, while the
module boundary is explicit here. The public API prefix remains unchanged.
"""
from fastapi import APIRouter

from app.api.v1 import applications, messages, recommendations, recruitments, teams

router = APIRouter(tags=["组队平台"])
router.include_router(teams.router)
router.include_router(recruitments.router)
router.include_router(applications.router)
router.include_router(recommendations.router)
router.include_router(messages.router)

__all__ = ["router"]
