# ChronoSpace 时空序

**ChronoSpace 时空序**：面向校园有限资源的时间—空间协同调度平台（Django + Vue3 + MySQL + MinIO）。

在原 Java 课程设计《校园活动智能管理与资源调度平台》的领域模型和业务规则基础上，重新设计并实现 Web 版本。系统围绕“活动发布—冲突检测—审批—资源使用—统计治理”闭环，重点解决校园场地/设备冲突、审批越权、重复占用和资源超卖问题。

---

## 1. 项目介绍

### 核心能力

- **身份与授权分离**：学生/教师/管理员三种身份来自人员台账；组织活动能力 `is_organizer` 由管理员单独授予，教师默认不能组织。
- **活动全流程**：草稿 → 待审批 → 已通过/已驳回，支持撤回、取消、锁定草稿、管理员接管。
- **报名闭环**：活动审批通过后生成分享二维码，公开报名页支持报名、审核、候补、核销和名单导出。
- **报名调度**：报名容量/截止/重复校验；满员进入候补，取消后按顺序自动递补；登录用户报名时检测个人日程冲突。
- **我的报名与日历**：报名凭证二维码、本人取消报名、日历区分“我组织的”和“我报名的”活动。
- **变更通知**：活动时间/地点变更或取消时，通知所有报名者。
- **类型化冲突检测**：场地重叠、设备不足、容量超限、场地维护、组织者同时段冲突；ERROR 级冲突阻断审批。
- **审批与裁决**：冲突详情、允许/拒绝裁决、强制通过（理由必填 + 审计）；同场地两个待审批申请采用“先提交先处理”，不能都被通过。
- **设备绑定**：发布/编辑活动时可绑定设备和数量，按时间段做库存校验，防止超卖。
- **捆绑模板**：一个模板可配置多台设备及数量，适合会议、讲座等组合场景。
- **推荐解释**：基于日期、时长、人数、场地类型、设备需求的推荐结果，带因子贡献、排除原因、反事实和策略说明。
- **统计与治理**：场地时间利用率、设备利用率、部门活动量、热门时段、冲突率、平均审批时长、Excel 导出。
- **邮箱 Token**：注册邮箱激活、未激活禁止登录、邮箱找回密码；Token 只存哈希且一次性使用。
- **对象存储**：头像、活动封面、通用上传文件统一存储到 MinIO，MinIO 由 docker-compose 内部容器提供。
- **搜索与筛选**：活动、场地、设备、用户、审计、使用记录支持关键词模糊搜索和条件筛选。
- **通知与审计**：审批/授权/系统通知、未读数同步、审计日志查询。
- **使用确认与爽约记录**：活动通过后可确认场地使用或标记爽约，不做诚信分计算/排名。

### 已移除的功能

根据课程需求变更，以下功能已删除，不再作为未完成项：

- 活动开始/结束；
- 点赞、评论、收藏；
- 活动优先级、诚信黑名单、诚信分/排名；
- 用户与授权页的账号禁用/启用。

---

## 2. 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12、Django 4.2、Django REST Framework、SimpleJWT |
| 数据库 | MySQL 8.0（测试可使用 SQLite） |
| 对象存储 | MinIO（S3 兼容，docker-compose 容器） |
| 前端 | Vue 3、Vite、Vue Router、Pinia、Element Plus、ECharts |
| 部署 | Docker、Docker Compose、Nginx、Gunicorn |
| CI | GitHub Actions |

---

## 3. 目录结构

```text
ChronoSpace-Scheduler/
├── backend/
│   ├── activities/          # 活动、状态机、冲突检测、审批
│   ├── audit/               # 审计日志
│   ├── common/              # 统一返回、分页、权限、上传、对象存储
│   ├── config/              # Django settings / urls / wsgi
│   ├── integrity/           # 使用确认、爽约记录
│   ├── notifications/       # 消息通知
│   ├── recommend/           # 推荐解释引擎
│   ├── resources/           # 场地、设备、捆绑模板
│   ├── stats/               # 统计与 Excel 导出
│   ├── users/               # 注册登录、台账、组织授权、邮箱 Token
│   ├── sql/init.sql         # MySQL 建表参考脚本
│   ├── Dockerfile
│   ├── entrypoint.sh
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── .github/workflows/ci.yml
├── docker-compose.yaml
├── .env.example
└── README.md
```

---

## 4. 环境依赖

### 本地开发

- Python **3.12+**
- Node.js **20+**、npm
- MySQL **8.0+**
- 可选：MinIO（本地不启用时使用 `backend/media/` 文件存储）

### 容器化部署

- Docker Engine 24+
- Docker Compose v2
- 建议至少 4 GB 内存

---

## 5. 本地开发启动

### 5.1 后端

```bash
cd backend

# 1) 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2) 安装依赖
pip install -r requirements.txt

# 3) 配置数据库（二选一）
# 方式 A：MySQL
export DB_ENGINE=mysql
export DB_HOST=127.0.0.1
export DB_PORT=3306
export DB_NAME=campus_scheduler_web
export DB_USER=root
export DB_PASSWORD=123456

# 方式 B：本地快速使用 SQLite
# export DB_ENGINE=sqlite

# 4) 迁移、初始化、启动
python manage.py migrate
python manage.py seed
python manage.py ensure_admin
python manage.py seed_demo          # 可选：生成演示数据
python manage.py runserver 0.0.0.0:8000
```

后端默认地址：`http://127.0.0.1:8000`

健康检查：`http://127.0.0.1:8000/api/common/health/`

### 5.2 前端

```bash
cd frontend
npm install
npm run dev
```

前端默认地址：`http://127.0.0.1:5173`，Vite 会把 `/api` 和 `/media` 代理到 `http://127.0.0.1:8000`。

### 5.3 默认管理员

本地默认：

- 用户名：`admin`
- 密码：`admin123`

生产/容器部署时不要使用默认密码，请在 `.env` 中设置 `ADMIN_USERNAME`、`ADMIN_PASSWORD`。每次容器启动都会执行 `python manage.py ensure_admin`，从环境变量同步账号密码。

---

## 6. Docker Compose 容器化部署

### 6.1 服务组成

```text
┌──────────────┐       ┌──────────────┐
│   frontend   │──────▶│   backend    │
│ Nginx + Vue  │ /api  │ Django + Gunicorn
└──────────────┘       └──────┬───────┘
                              │
                 ┌────────────┴────────────┐
                 ▼                         ▼
          ┌─────────────┐          ┌─────────────┐
          │    MySQL    │          │    MinIO    │
          │     8.0     │          │  S3 兼容    │
          └─────────────┘          └─────────────┘
```

包含服务：

| 服务 | 作用 | 默认端口 |
|---|---|---:|
| `db` | MySQL 8.0 | 3306 |
| `minio` | MinIO 对象存储 | 9000/9001 |
| `backend` | Django + Gunicorn | 8000 |
| `frontend` | Vue 静态资源 + Nginx 反向代理 | 8080 |

### 6.2 部署步骤

```bash
# 1) 准备环境变量
cp .env.example .env

# 2) 必须修改 .env 中的密码和密钥
#    ADMIN_PASSWORD、DJANGO_SECRET_KEY、MYSQL_ROOT_PASSWORD、
#    DB_PASSWORD、MINIO_SECRET_KEY

# 3) 构建并启动
docker compose -f docker-compose.yaml up -d --build

# 4) 查看状态和日志
docker compose -f docker-compose.yaml ps
docker compose -f docker-compose.yaml logs -f backend

# 5) 浏览器访问
# 前端：     http://localhost:8080
# 后端 API： http://localhost:8000/api/
# MinIO 控制台：http://localhost:9001
```

首次启动时 `backend/entrypoint.sh` 会自动执行：

1. `wait_for_db` 等待 MySQL；
2. `migrate` 建表；
3. `seed` 基础数据；
4. `ensure_admin` 从 `.env` 创建/更新管理员；
5. `seed_demo`（`SEED_DEMO=1` 时）生成演示数据；
6. `collectstatic`；
7. 启动 Gunicorn。

### 6.3 管理员账号同步

`.env`：

```dotenv
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your-strong-password
ADMIN_EMAIL=admin@example.com
ADMIN_NAME=系统管理员
```

每次 `docker compose up` 或重启 `backend` 都会从环境变量同步：

- 已存在同名用户：更新密码、角色、邮箱、启用状态；
- 不存在：创建超级管理员。

> 修改 `ADMIN_USERNAME` 会创建新管理员；旧用户名账号不会自动删除，避免误删历史数据。

### 6.4 常用运维命令

```bash
# 停止
docker compose -f docker-compose.yaml down

# 重新构建后端
docker compose -f docker-compose.yaml up -d --build backend

# 查看迁移
docker compose -f docker-compose.yaml exec backend python manage.py showmigrations

# 进入 backend shell
docker compose -f docker-compose.yaml exec backend sh

# 备份 MySQL
docker compose -f docker-compose.yaml exec -T db \
  mysqldump -u root -p"$MYSQL_ROOT_PASSWORD" campus_scheduler_web > backup.sql

# 清空所有数据卷（危险，会删除数据库和 MinIO 文件）
docker compose -f docker-compose.yaml down -v
```

---

## 7. MinIO 对象存储

### 7.1 存储内容

- 用户头像：`avatars/`
- 活动封面/通用图片：`uploads/images/`
- 通用附件：`uploads/files/`

MinIO bucket 默认：`campus-media`，对象前缀：`media/`。

### 7.2 配置

`.env`：

```dotenv
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=change-this-minio-password
MINIO_BUCKET=campus-media
MINIO_MEDIA_PREFIX=media
MINIO_PUBLIC_URL=http://localhost:9000
MINIO_PORT=9000
MINIO_CONSOLE_PORT=9001
```

容器内部：

- `MINIO_ENDPOINT=http://minio:9000`（后端访问）
- `MINIO_PUBLIC_URL=http://localhost:9000`（浏览器访问；部署到服务器时改成服务器域名/IP）

后端启动时会执行 `python manage.py init_minio`，由 Django 调用 MinIO API：

```text
创建 campus-media bucket
设置匿名只读策略
```

不需要额外拉取 `minio/mc` 镜像。后端通过 `django-storages` 的 S3 后端写入 MinIO，上传接口返回 MinIO 公网 URL。

### 7.3 本地回退

不设置 `USE_MINIO=1` 时，Django 使用本地 `backend/media/`，方便不启动 MinIO 的开发。容器部署默认 `USE_MINIO=1`。

> 旧版本已经存在本地 `backend/media/` 的文件不会自动迁移到 MinIO；如需迁移，使用 `mc cp --recursive` 或重新上传。

---

## 8. CI（GitHub Actions）

工作流文件：`.github/workflows/ci.yml`

### 触发时机

- push 到 `main`
- Pull Request 提交到 `main`
- 手动 `workflow_dispatch`

### 任务

| Job | 内容 |
|---|---|
| `backend-test` | Python 3.12，安装依赖，`manage.py check`，运行全部 API 测试（SQLite + locmem 邮件后端） |
| `frontend-build` | Node 20，`npm ci`，`npm run build` |
| `compose-check` | `docker compose config` 校验 compose 文件 |

CI 当前只做持续集成；CD（自动部署到服务器）在最后收尾阶段再补。

### 本地执行与 CI 相同的命令

```bash
# 后端
cd backend
DB_ENGINE=sqlite \
EMAIL_BACKEND=django.core.mail.backends.locmem.EmailBackend \
python manage.py check
DB_ENGINE=sqlite \
EMAIL_BACKEND=django.core.mail.backends.locmem.EmailBackend \
python manage.py test -v 2

# 前端
cd frontend
npm ci
npm run build

# Compose
docker compose -f docker-compose.yaml config
```

当前测试覆盖所有 API 路由/动作，包括认证、用户与台账、场地/设备/模板、活动 CRUD/审批/冲突、设备绑定与出入库、推荐、报名/候补/核销/个人日程冲突、使用确认、统计导出、审计和通知。逐项对照见 [`docs/API测试清单.md`](docs/API测试清单.md)。

---

## 9. 主要 API

所有业务接口以 `/api/` 开头，统一返回：

```json
{ "code": 0, "message": "success", "data": {} }
```

- 认证：`/api/users/login/`、`/register/`、`/token/refresh/`
- 邮箱：`/api/users/verify-email/{token}/`、`/password-reset/`
- 活动：`/api/activities/`、`/submit/`、`/approve/`、`/reject/`、`/override/`
- 冲突：`/api/conflicts/check/`、`/api/conflict-logs/`
- 资源：`/api/venues/`、`/api/equipment/`、`/api/bundles/templates/`
- 推荐：`/api/recommend/`
- 统计：`/api/stats/dashboard/`、`/api/export/activities/`
- 通知：`/api/notifications/`、`/unread_count/`、`/mark_all_read/`
- 审计：`/api/audit/`

完整清单可查看各 app 的 `urls.py`。

---

## 10. 环境变量

| 变量 | 说明 | 默认 |
|---|---|---|
| `DJANGO_SECRET_KEY` | Django 密钥 | 开发默认值（生产必须改） |
| `DJANGO_DEBUG` | 调试模式 | `1`；compose 默认 `0` |
| `DJANGO_ALLOWED_HOSTS` | 允许域名，逗号分隔 | `*` |
| `DB_ENGINE` | `mysql` 或 `sqlite` | `mysql` |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` | MySQL 连接 | 见 settings |
| `DB_HOST` / `DB_PORT` | MySQL 地址/端口 | `127.0.0.1:3306` |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | 管理员账号 | `admin/admin123` |
| `ADMIN_EMAIL` / `ADMIN_NAME` | 管理员邮箱/名称 | 示例值 |
| `USE_MINIO` | 是否启用 MinIO | `0` |
| `MINIO_ENDPOINT` | 后端访问 MinIO 地址 | `http://minio:9000` |
| `MINIO_PUBLIC_URL` | 浏览器访问 MinIO 地址 | `http://localhost:9000` |
| `MINIO_BUCKET` | 桶名 | `campus-media` |
| `MINIO_ACCESS_KEY` / `MINIO_SECRET_KEY` | MinIO 凭据 | `minioadmin` |
| `EMAIL_BACKEND` | 邮件后端 | console |
| `FRONTEND_BASE_URL` | 邮件链接前端地址 | `http://localhost:5173` |
| `SEED_DEMO` | 是否生成演示数据 | compose 默认 `1` |

---

## 11. 测试

```bash
cd backend
DB_ENGINE=sqlite python manage.py test
```

当前共 65 个测试，覆盖范围包括：

- 健康检查、文件上传；
- 注册/登录/刷新/退出/改密/邮箱激活/找回密码；
- 用户台账、管理员用户管理、组织授权；
- 场地/设备/模板 CRUD；
- 活动 CRUD、状态流转、审批/驳回/强制通过/解锁；
- 冲突预检、裁决、设备绑定/出库/归还；
- 推荐、使用确认/爽约、统计、导出、审计、通知。

---

## 12. 常见问题

### 1）后端启动提示数据库连接失败

- 本地 MySQL 未启动，或 `DB_HOST/DB_PORT/DB_PASSWORD` 不正确；
- 可临时设置 `DB_ENGINE=sqlite` 验证代码。

### 2）容器启动后前端 502

- 等 `backend` 健康检查通过：`docker compose ps`；
- 查看 `docker compose logs backend`，通常是 MySQL 未就绪或迁移失败。

### 3）上传图片返回 MinIO 地址但浏览器打不开

- 确认 `MINIO_PUBLIC_URL` 是浏览器可访问的地址；
- 部署在服务器时不能继续用 `localhost`，要改成服务器 IP/域名；
- 查看后端日志里 `MinIO bucket 已就绪：campus-media` 是否出现；确认 `MINIO_PUBLIC_URL` 可访问。

### 4）修改管理员密码不生效

- 改 `.env` 后执行 `docker compose up -d backend`，entrypoint 会重新执行 `ensure_admin`；
- 仅 `docker compose restart backend` 也会重新执行 entrypoint。

### 5）CI 中测试使用 MySQL 吗？

当前 CI 使用 SQLite，保证测试快速且不依赖外部服务；生产/容器使用 MySQL。数据库结构由 Django migrations 保证一致。
