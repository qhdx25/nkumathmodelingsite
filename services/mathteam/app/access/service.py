"""Permission lookup and administration services."""
from collections.abc import Iterable

from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.access.catalog import (
    BUSINESS_ROLE_IDENTITY,
    DEFAULT_IDENTITY_PERMISSIONS,
    IDENTITY_SEED,
    PERMISSION_SEED,
)
from app.access.models import (
    AccessAuditLog,
    IdentityDefinition,
    IdentityPermission,
    PermissionDefinition,
    UserIdentity,
)
from app.core.exceptions import BusinessError
from app.models.user import User


def seed_access_control(db: Session) -> None:
    """Seed definitions once while preserving every later operator choice."""
    identities = {
        item.key: item for item in db.scalars(select(IdentityDefinition)).all()
    }
    for key, name, description, sort_order in IDENTITY_SEED:
        identity = identities.get(key)
        if identity is None:
            identity = IdentityDefinition(
                key=key,
                name=name,
                description=description,
                sort_order=sort_order,
                permissions_initialized=False,
            )
            db.add(identity)
            identities[key] = identity
        else:
            identity.name = name
            identity.description = description
            identity.sort_order = sort_order

    permissions = {
        item.key: item
        for item in db.scalars(select(PermissionDefinition)).all()
    }
    for key, module, action, name, description, sort_order in PERMISSION_SEED:
        permission = permissions.get(key)
        if permission is None:
            permission = PermissionDefinition(
                key=key,
                module=module,
                action=action,
                name=name,
                description=description,
                sort_order=sort_order,
            )
            db.add(permission)
            permissions[key] = permission
        else:
            permission.module = module
            permission.action = action
            permission.name = name
            permission.description = description
            permission.sort_order = sort_order

    db.flush()
    for identity in identities.values():
        if identity.permissions_initialized:
            continue
        for key in DEFAULT_IDENTITY_PERMISSIONS.get(identity.key, set()):
            if key in permissions:
                db.add(
                    IdentityPermission(
                        identity_key=identity.key,
                        permission_key=key,
                    )
                )
        identity.permissions_initialized = True
    db.commit()


def user_identity_keys(db: Session, user: User) -> set[str]:
    base = BUSINESS_ROLE_IDENTITY[user.role]
    assigned = set(
        db.scalars(
            select(UserIdentity.identity_key).where(
                UserIdentity.user_id == user.id
            )
        ).all()
    )
    if user.is_admin:
        assigned.add("website_operator")
    return {base, *assigned}


def permission_keys_for_user(db: Session, user: User) -> set[str]:
    identities = user_identity_keys(db, user)
    return set(
        db.scalars(
            select(IdentityPermission.permission_key).where(
                IdentityPermission.identity_key.in_(identities)
            )
        ).all()
    )


def has_permission(db: Session, user: User, permission_key: str) -> bool:
    return permission_key in permission_keys_for_user(db, user)


def require_permission_keys(
    db: Session,
    user: User,
    keys: Iterable[str],
    *,
    require_all: bool = False,
) -> None:
    granted = permission_keys_for_user(db, user)
    requested = set(keys)
    allowed = requested.issubset(granted) if require_all else bool(
        requested & granted
    )
    if not allowed:
        raise HTTPException(
            status_code=403,
            detail="当前身份没有执行此操作的权限",
        )


def identity_summaries(db: Session, keys: set[str]) -> list[dict]:
    if not keys:
        return []
    rows = db.scalars(
        select(IdentityDefinition)
        .where(IdentityDefinition.key.in_(keys))
        .order_by(IdentityDefinition.sort_order, IdentityDefinition.key)
    ).all()
    return [
        {
            "key": row.key,
            "name": row.name,
            "description": row.description,
            "sort_order": row.sort_order,
            "is_builtin": row.is_builtin,
        }
        for row in rows
    ]


def matrix(db: Session) -> dict:
    identities = list(
        db.scalars(
            select(IdentityDefinition).order_by(
                IdentityDefinition.sort_order, IdentityDefinition.key
            )
        ).all()
    )
    permissions = list(
        db.scalars(
            select(PermissionDefinition).order_by(
                PermissionDefinition.sort_order, PermissionDefinition.key
            )
        ).all()
    )
    maps: dict[str, list[str]] = {identity.key: [] for identity in identities}
    for identity_key, permission_key in db.execute(
        select(
            IdentityPermission.identity_key,
            IdentityPermission.permission_key,
        )
    ).all():
        maps.setdefault(identity_key, []).append(permission_key)
    return {
        "identities": [
            {
                "key": identity.key,
                "name": identity.name,
                "description": identity.description,
                "sort_order": identity.sort_order,
                "is_builtin": identity.is_builtin,
                "permission_keys": sorted(maps.get(identity.key, [])),
            }
            for identity in identities
        ],
        "permissions": [
            {
                "key": permission.key,
                "module": permission.module,
                "action": permission.action,
                "name": permission.name,
                "description": permission.description,
                "sort_order": permission.sort_order,
            }
            for permission in permissions
        ],
    }


def update_identity_permissions(
    db: Session,
    operator: User,
    identity_key: str,
    permission_keys: list[str],
) -> dict:
    identity = db.get(IdentityDefinition, identity_key)
    if identity is None:
        raise BusinessError("身份不存在", code=40410, http_status=404)

    requested = set(permission_keys)
    known = set(db.scalars(select(PermissionDefinition.key)).all())
    unknown = requested - known
    if unknown:
        raise BusinessError(
            f"包含未知权限：{', '.join(sorted(unknown))}",
            code=40010,
            http_status=400,
        )

    if identity_key == "website_operator":
        required = {"permissions.manage", "users.manage"}
        if not required.issubset(requested):
            raise BusinessError(
                "为保证系统可运维，网站运维管理员必须保留权限管理与用户管理权限",
                code=40011,
                http_status=400,
            )

    before = set(
        db.scalars(
            select(IdentityPermission.permission_key).where(
                IdentityPermission.identity_key == identity_key
            )
        ).all()
    )
    db.execute(
        delete(IdentityPermission).where(
            IdentityPermission.identity_key == identity_key
        )
    )
    for key in sorted(requested):
        db.add(
            IdentityPermission(
                identity_key=identity_key,
                permission_key=key,
                granted_by=operator.id,
            )
        )
    identity.permissions_initialized = True
    db.add(
        AccessAuditLog(
            operator_id=operator.id,
            action="update_identity_permissions",
            target=identity_key,
            detail=(
                f"added={sorted(requested - before)};"
                f"removed={sorted(before - requested)}"
            ),
        )
    )
    db.commit()
    return matrix(db)


def user_access_rows(
    db: Session, keyword: str | None, skip: int, limit: int
) -> tuple[list[dict], int]:
    statement = select(User)
    if keyword:
        pattern = f"%{keyword.strip()}%"
        statement = statement.where(
            User.username.ilike(pattern)
            | User.real_name.ilike(pattern)
            | User.email.ilike(pattern)
        )
    total = int(
        db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    )
    users = list(
        db.scalars(
            statement.order_by(User.id).offset(skip).limit(limit)
        ).all()
    )
    rows = []
    for user in users:
        identities = user_identity_keys(db, user)
        rows.append(
            {
                "id": user.id,
                "username": user.username,
                "real_name": user.real_name,
                "email": user.email,
                "role": user.role.value,
                "is_admin": user.is_admin,
                "identities": sorted(identities),
                "effective_permissions": sorted(
                    permission_keys_for_user(db, user)
                ),
            }
        )
    return rows, total


def update_user_identities(
    db: Session,
    operator: User,
    user_id: int,
    identity_keys: list[str],
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise BusinessError("用户不存在", code=40411, http_status=404)
    requested = set(identity_keys)
    known = set(db.scalars(select(IdentityDefinition.key)).all())
    if requested - known:
        raise BusinessError("包含未知身份", code=40012, http_status=400)
    if "website_operator" in requested and not user.is_admin:
        raise BusinessError(
            "网站运维管理员身份需通过账号管理员开关授权",
            code=40013,
            http_status=400,
        )
    if user.is_admin:
        requested.add("website_operator")

    base = BUSINESS_ROLE_IDENTITY[user.role]
    extras = requested - {base}
    db.execute(delete(UserIdentity).where(UserIdentity.user_id == user_id))
    for key in sorted(extras):
        db.add(
            UserIdentity(
                user_id=user_id,
                identity_key=key,
                assigned_by=operator.id,
            )
        )
    db.add(
        AccessAuditLog(
            operator_id=operator.id,
            action="update_user_identities",
            target=f"user:{user_id}",
            detail=f"identities={sorted(requested)}",
        )
    )
    db.commit()
    identities = user_identity_keys(db, user)
    return {
        "id": user.id,
        "username": user.username,
        "real_name": user.real_name,
        "email": user.email,
        "role": user.role.value,
        "is_admin": user.is_admin,
        "identities": sorted(identities),
        "effective_permissions": sorted(permission_keys_for_user(db, user)),
    }
