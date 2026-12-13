"""Default identities and permissions.

The catalog is seeded into the database. Authorization decisions always read the
database mapping, so an operator can change a business permission from the
administration UI without changing or redeploying backend code.
"""
from app.models.user import UserRole

IDENTITY_SEED = [
    ("student", "学生", "普通在校学生", 10),
    ("teacher", "教师", "指导教师", 20),
    ("association_staff", "协会干事", "协会日常事务执行成员", 30),
    ("council_member", "理事会成员", "参与协会治理和项目审议", 40),
    (
        "standing_council_member",
        "常务理事会成员",
        "负责协会重要事项的常务审议",
        50,
    ),
    ("presidium_member", "主席团成员", "负责协会战略与重大事项", 60),
    ("secretariat_member", "秘书处成员", "负责文档、会务和信息公开", 70),
    (
        "website_operator",
        "网站运维管理员",
        "维护平台账号、权限和基础配置",
        90,
    ),
]

PERMISSION_SEED = [
    ("teams.view", "teams", "view", "查看组队平台", "查看团队、招募与成员信息", 10),
    ("teams.create", "teams", "create", "创建或修改团队", "创建团队、发布招募及维护队伍", 20),
    ("teams.review", "teams", "approve", "审批组队申请", "接受或拒绝团队成员申请", 30),
    ("assessments.view", "assessments", "view", "查看线上测试", "查看测试列表和测试资料", 40),
    ("assessments.take", "assessments", "create", "参加线上测试", "提交作答并查询本人成绩", 50),
    ("assessments.create", "assessments", "create", "创建或修改测试", "创建、编辑和发布线上测试", 60),
    ("assessments.grade", "assessments", "approve", "批阅线上测试", "查看全部提交并评分", 70),
    ("funding.view", "funding", "view", "查看资金审批", "查看资金申请和审批进度", 80),
    ("funding.create", "funding", "create", "提交资金申请", "创建资金申请", 90),
    ("funding.approve", "funding", "approve", "审批资金申请", "批准或否决资金申请", 100),
    ("projects.view", "projects", "view", "查看项目", "查看项目概况、成员和进展", 110),
    ("projects.create", "projects", "create", "创建或修改项目", "创建项目、维护资料和发布进展", 120),
    ("projects.approve", "projects", "approve", "审批项目", "批准或否决项目申报", 130),
    ("documents.view", "documents", "view", "查看文档", "检索、预览和下载文档", 140),
    ("documents.create", "documents", "create", "创建文档", "上传文档并转换为 Markdown", 150),
    ("documents.manage", "documents", "manage", "管理文档", "归档、编辑和删除文档", 160),
    ("users.view", "users", "view", "查看用户", "查看用户列表和身份", 170),
    ("users.manage", "users", "manage", "管理用户", "调整账号状态和附加身份", 180),
    ("permissions.view", "permissions", "view", "查看权限矩阵", "查看身份及业务权限", 190),
    (
        "permissions.manage",
        "permissions",
        "manage",
        "调整权限矩阵",
        "动态调整身份对应的业务权限",
        200,
    ),
]

_TEAM_STAFF = {
    "teams.view",
    "teams.create",
    "teams.review",
}
_ASSESSMENT_STAFF = {
    "assessments.view",
    "assessments.create",
    "assessments.grade",
}
_FINANCE_VIEW = {"funding.view", "funding.create"}
_PROJECT_CREATE = {"projects.view", "projects.create"}
_DOCUMENT_VIEW = {"documents.view", "documents.create"}

DEFAULT_IDENTITY_PERMISSIONS = {
    "student": {
        "teams.view",
        "teams.create",
        "teams.review",
        "assessments.view",
        "assessments.take",
        "funding.view",
        "funding.create",
        "projects.view",
        "projects.create",
        "documents.view",
        "documents.create",
    },
    "teacher": {
        "teams.view",
        *_ASSESSMENT_STAFF,
        "funding.view",
        "projects.view",
        "documents.view",
        "documents.create",
    },
    "association_staff": {
        *_TEAM_STAFF,
        "assessments.view",
        *_FINANCE_VIEW,
        *_PROJECT_CREATE,
        *_DOCUMENT_VIEW,
    },
    "council_member": {
        "teams.view",
        "funding.view",
        "funding.approve",
        "projects.view",
        "projects.create",
        "projects.approve",
        *_DOCUMENT_VIEW,
    },
    "standing_council_member": {
        "teams.view",
        "funding.view",
        "funding.approve",
        "projects.view",
        "projects.create",
        "projects.approve",
        "documents.view",
        "documents.create",
        "documents.manage",
        "users.view",
    },
    "presidium_member": {
        "teams.view",
        "assessments.view",
        "funding.view",
        "funding.approve",
        "projects.view",
        "projects.create",
        "projects.approve",
        "documents.view",
        "documents.create",
        "documents.manage",
        "users.view",
        "permissions.view",
    },
    "secretariat_member": {
        "teams.view",
        "funding.view",
        *_PROJECT_CREATE,
        "documents.view",
        "documents.create",
        "documents.manage",
        "users.view",
        "permissions.view",
    },
    # 运维身份负责系统治理，不默认带来“参加测试”等个人业务资格。
    "website_operator": {
        key for key, *_ in PERMISSION_SEED if key != "assessments.take"
    },
}

BUSINESS_ROLE_IDENTITY = {
    UserRole.STUDENT: "student",
    UserRole.LEADER: "student",
    UserRole.TEACHER: "teacher",
}
