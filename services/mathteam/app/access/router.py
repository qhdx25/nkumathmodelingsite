"""Identity and permission administration API."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.access import service
from app.access.schemas import (
    AccessSummaryOut,
    AccessUserOut,
    PermissionAssignmentUpdate,
    PermissionMatrixOut,
    UserIdentityUpdate,
)
from app.api.deps import DB, CurrentUser, require_permission
from app.schemas.common import Page
from app.models.user import User

router = APIRouter(prefix="/access", tags=["身份与权限"])
PermissionViewer = Annotated[User, Depends(require_permission("permissions.view"))]
PermissionManager = Annotated[
    User, Depends(require_permission("permissions.manage"))
]
UserViewer = Annotated[User, Depends(require_permission("users.view"))]
UserManager = Annotated[User, Depends(require_permission("users.manage"))]


@router.get("/me", response_model=AccessSummaryOut, summary="我的身份与有效权限")
def my_access(current: CurrentUser, db: DB) -> dict:
    keys = service.user_identity_keys(db, current)
    return {
        "identities": service.identity_summaries(db, keys),
        "permissions": sorted(service.permission_keys_for_user(db, current)),
    }


@router.get(
    "/matrix",
    response_model=PermissionMatrixOut,
    summary="查看身份权限矩阵",
)
def permission_matrix(db: DB, _: PermissionViewer) -> dict:
    return service.matrix(db)


@router.put(
    "/identities/{identity_key}/permissions",
    response_model=PermissionMatrixOut,
    summary="动态调整身份权限",
)
def update_permissions(
    identity_key: str,
    payload: PermissionAssignmentUpdate,
    current: PermissionManager,
    db: DB,
) -> dict:
    return service.update_identity_permissions(
        db, current, identity_key, payload.permission_keys
    )


@router.get(
    "/users",
    response_model=Page[AccessUserOut],
    summary="查看用户身份",
)
def access_users(
    db: DB,
    _: UserViewer,
    keyword: Annotated[str | None, Query(max_length=120)] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[AccessUserOut]:
    items, total = service.user_access_rows(db, keyword, skip, limit)
    return Page(items=items, total=total, skip=skip, limit=limit)


@router.put(
    "/users/{user_id}/identities",
    response_model=AccessUserOut,
    summary="调整用户附加身份",
)
def update_user_identities(
    user_id: int,
    payload: UserIdentityUpdate,
    current: UserManager,
    db: DB,
) -> dict:
    return service.update_user_identities(
        db, current, user_id, payload.identities
    )
