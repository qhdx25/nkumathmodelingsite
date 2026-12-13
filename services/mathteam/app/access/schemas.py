"""Schemas for identity and permission administration."""

from pydantic import BaseModel, Field


class IdentityOut(BaseModel):
    key: str
    name: str
    description: str | None = None
    sort_order: int = 0
    is_builtin: bool = True


class PermissionOut(BaseModel):
    key: str
    module: str
    action: str
    name: str
    description: str | None = None
    sort_order: int = 0


class PermissionMatrixRow(IdentityOut):
    permission_keys: list[str] = Field(default_factory=list)


class PermissionMatrixOut(BaseModel):
    identities: list[PermissionMatrixRow]
    permissions: list[PermissionOut]


class PermissionAssignmentUpdate(BaseModel):
    permission_keys: list[str]


class AccessSummaryOut(BaseModel):
    identities: list[IdentityOut]
    permissions: list[str]


class AccessUserOut(BaseModel):
    id: int
    username: str
    real_name: str | None = None
    email: str
    role: str
    is_admin: bool
    identities: list[str]
    effective_permissions: list[str]


class UserIdentityUpdate(BaseModel):
    identities: list[str]
