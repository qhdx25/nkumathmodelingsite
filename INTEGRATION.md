# 官网与线上 OA 平台部署

官网保持根目录 Vue 项目，`/admin` 为线上 OA 平台入口。独立模块位于 `services/mathteam/`，来源 Team 分支提交 `226a437`，官网基础为 main 提交 `078321c`。旧的 `/team` 官网占位页及数据已删除，官网入口整页跳转到独立 OA 应用。

## 官网项目

- Root Directory：仓库根目录。
- 安装：`npm ci`；构建：`npm run build`；产物：`dist`。
- 官网不再依赖 `VITE_TEAM_PLATFORM_URL`；“线上OA平台”入口统一指向同源 `/admin/`。
- 官网与 OA 是两个独立 SPA，`assets/portalAccess.js` 负责把官网中的 `/admin` 链接交给浏览器整页跳转。
- 保留根目录 `vercel.json`，官网其他导航不变。

## OA 前端

- 工程目录：`services/mathteam/web`。
- 本地开发：`npm run dev`，接口代理仍为 `/api/v1` 与 `/ws`。
- 生产子路径构建：`npm ci && npm run build:admin`；产物：`dist`，部署到官网静态根目录的 `admin/` 目录。
- 未显式配置 `VITE_API_BASE`、`VITE_WS_BASE` 时，客户端自动使用 `/admin/api/v1` 与 `/admin/ws`；跨域部署时可改为完整 URL。
- `services/mathteam/deploy/nginx/mathteam.conf` 提供官网、OA SPA、API 与 WebSocket 的同源部署配置。

## 后端

在支持持久运行与 WebSocket 的容器或服务器部署 `services/mathteam`，使用其中 Dockerfile。对外使用 HTTPS/WSS，将流量转发至容器 8000 端口。不要将后端数据库地址写入前端变量。

环境变量：

```dotenv
ENVIRONMENT=production
SECRET_KEY=替换为随机长密钥
DATABASE_URL=postgresql+psycopg://用户:密码@数据库地址:5432/mathteam
AUTO_CREATE_TABLES=false
SEED_DEMO_DATA=false
ALLOWED_ORIGINS=https://你的OA平台域名
CHAT_UPLOAD_DIR=/data/chat
RESUME_UPLOAD_DIR=/data/resumes
ASSESSMENT_UPLOAD_DIR=/data/assessments
DOCUMENT_UPLOAD_DIR=/data/documents
```

首次发布先在同环境执行 `alembic upgrade head`，再启动应用。挂载持久卷到 `/data`；数据库使用独立 PostgreSQL 并配置备份。生产库不复制本地演示 SQLite 数据库。跨域 WebSocket 代理需保留 Upgrade 与 Sec-WebSocket-Protocol 头。

本项目新增的文档转换依赖 `pypdf` 与 `python-docx`，已写入后端 `requirements.txt`。发布前应确认 `/data/documents` 可写，并备份数据库后再执行新增迁移。

## 上线验收与回滚

1. `/admin/health` 正常，迁移成功，生产环境不写入演示数据。
2. 官网首页与导航显示“线上OA平台”，点击后整页进入 `/admin/`；旧 `/team` 不再提供静态页面。
3. OA 首页、注册、登录、团队详情正常；直接刷新 `/admin/` 下的任意前端路由仍进入 OA。
4. 网站运维管理员可在“身份与权限”中修改并保存权限矩阵，业务接口即时生效。
5. 验证组队申请审批、资金审批、线上测试、项目申报、Markdown 文档转换/下载及教师上传按钮样式。
6. 验收通过后合并 `deploy/mathteam`，先发布后端，再原子切换前端目录并重载 Nginx。

平台部署失败时可回滚独立平台与官网构建产物；回滚入口地址时同步恢复旧 Nginx 配置并重载。新增迁移 `f6b8c0d2e4a1` 和 `e4a7b9c1d2f3` 提供了 `downgrade()`，但生产回退前应先备份项目和文档数据，并确认旧版本代码不再访问新增表。
