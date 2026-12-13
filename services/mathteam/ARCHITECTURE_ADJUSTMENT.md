# 架构调整实施说明

## 目标与结果

本调整将平台从“统一后台 + 角色枚举”升级为“独立业务模块 + 数据库驱动权限”：

```text
Vue 3 工作台
  ├─ 组队平台      /teams
  ├─ 线上测试      /assessments
  ├─ 资金审批      /funding
  ├─ 项目申报      /projects
  ├─ 文档系统      /documents
  └─ 身份与权限    /admin/access
              │
              ▼
FastAPI 模块路由 + require_permission(...)
              │
              ▼
identity_definitions / identity_permissions
permission_definitions / user_identities
```

所有 URL 仍位于 `/api/v1`，模块拆分不改变既有业务接口地址。

## 身份与权限

内置身份：

- 学生
- 教师
- 协会干事
- 理事会成员
- 常务理事会成员
- 主席团成员
- 秘书处成员
- 网站运维管理员

身份对应权限存放在 `identity_permissions`。权限判断不会读取静态角色分支，而是通过 `require_permission(...)` 查询当前用户所有身份的有效权限。网站运维管理员可在 `/admin/access` 勾选保存；下一次后端请求立即按新矩阵校验。

`users.is_admin` 保留为兼容字段，数据库权限层会将其映射为“网站运维管理员”身份。网站运维管理员必须至少保留用户管理和权限管理权限，避免系统失去可运维能力。

## 项目与文档

项目状态机：

```text
draft → pending → approved
              └→ rejected → pending
```

- 创建、修改、提交要求 `projects.create`。
- 批准或否决要求 `projects.approve`。
- 所有查看项目详情操作要求 `projects.view`。
- 提交前至少需要一份关联文档。
- 获批项目会出现在项目首页，并返回最新进展、成员、预算和文档统计。

文档支持 `.md/.markdown/.txt/.pdf/.docx`。上传内容先转换为 Markdown，数据库保存 Markdown 正文，磁盘只保存规范化后的 `.md` 文件。检索可使用 `keyword`、`category`、`project_id` 和 `tag`。

## 迁移与回退

新增迁移：

1. `e4a7b9c1d2f3_add_access_control.py`
2. `f6b8c0d2e4a1_add_projects_and_documents.py`

升级：

```bash
cd services/mathteam
alembic upgrade head
```

回退一个架构步骤：

```bash
alembic downgrade e4a7b9c1d2f3
```

回退到本调整前：

```bash
alembic downgrade a9d4e6f81b20
```

生产回退前必须备份 PostgreSQL 和 `/data/documents`。代码层回退可切换到部署分支原提交 `0d2a786` 或本次分支中的独立检查点提交。
