# 校园活动智能管理与资源调度平台（Web 版）

《Web 开发技术》课程大作业 —— Django + Vue3 前后端分离项目。

在原 Java 课程设计《校园活动智能管理与资源调度平台》基础上，在保留原系统领域模型和业务规则的基础上，重新设计 Web 架构并增加权限、冲突裁决、报名等能力，并使用 **Django + DRF（后端）+ Vue3（前端）** 重新实现，补齐全部加分项。

## 一、技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Django 4.2 + Django REST Framework（DRF）+ simplejwt（JWT）|
| 数据库 | MySQL 8.0 |
| 前端 | Vue3 + Vite + Vue Router + Pinia + Element Plus + ECharts + marked |
| 跨域 | django-cors-headers |

## 二、目录结构

```
Web课设/
├── backend/                  # Django 后端
│   ├── config/               # 项目配置（settings/urls/wsgi/asgi）
│   ├── common/               # 公共基础设施（统一返回/分页/权限/上传/seed）
│   ├── users/                # 用户与认证（注册/登录/JWT/改密/找回密码）
│   ├── resources/            # 场地 / 设备 / 捆绑模板
│   ├── activities/           # 活动 + 状态机 + 冲突检测 + 审批 + 资源捆绑
│   ├── recommend/            # 多因子智能推荐引擎
│   ├── integrity/            # 签到 / 使用确认 / 诚信度
│   ├── stats/                # 统计报表 + Excel 导出
│   ├── audit/                # 审计日志
│   ├── social/               # 评论 / 点赞 / 收藏
│   ├── notifications/        # 消息通知
│   ├── sql/init.sql          # 建表 SQL 脚本（交付物）
│   └── requirements.txt
├── frontend/                 # Vue3 前端
│   ├── src/api/              # axios 封装 + 全部接口
│   ├── src/router/           # 路由（权限路由守卫）
│   ├── src/stores/           # Pinia 登录状态
│   ├── src/layouts/          # 主布局（侧边栏 + 顶栏）
│   └── src/views/            # 23 个页面
└── docs/设计报告.md           # 课程设计报告
```

## 三、后端启动

```bash
cd backend

# 1. 创建并激活虚拟环境
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置数据库（MySQL 8.0，默认 root/123456，库名 campus_scheduler_web）
#    可修改 config/settings.py 或通过环境变量 DB_USER / DB_PASSWORD / DB_NAME 覆盖
#    先确保 MySQL 已启动，库已存在（不存在会自动在 migrate 时报错，先手动建库）：
#    mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS campus_scheduler_web DEFAULT CHARACTER SET utf8mb4;"

# 4. 生成迁移并建表
python manage.py makemigrations
python manage.py migrate

# 5. 初始化管理员与示例数据
python manage.py seed

# 6. 启动服务（默认 http://127.0.0.1:8000）
python manage.py runserver
```

> 说明：`sql/init.sql` 为交付所需的建表 SQL 脚本，schema 与 models 一致；
> 推荐用 `migrate` 建表（会自动创建 Django 内置 auth 表）。

## 四、前端启动

```bash
cd frontend

npm install
npm run dev     # 默认 http://localhost:5173
```

前端已配置 Vite 代理，把 `/api` 与 `/media` 转发到 `http://127.0.0.1:8000`。

## 五、测试账号

| 角色 | 账号 | 密码 | 说明 |
|------|------|------|------|
| 管理员 | admin | admin123 | 审批、资源、用户、授权、审计 |
| 学生（未授权） | student | student123 | 可浏览/报名，不能发布活动 |
| 教师（未授权） | teacher | teacher123 | 默认不可组织活动 |
| 学生（已授权组织者） | organizer | organizer123 | 可发布/管理自己的活动 |

## 六、已实现功能对照（含全部加分项）

**基础要求**
- [x] Django + DRF 提供 RESTful 接口，前后端分离
- [x] 用户模块：注册 / 登录 / 退出 / 密码加密 / 修改密码 / 找回密码
- [x] 数据 CRUD：用户、场地、设备、活动、捆绑模板等 5+ 核心实体
- [x] REST 风格接口 + 统一返回格式 `{code, message, data}` + 统一异常处理
- [x] MySQL 数据库 + 建表 SQL 脚本
- [x] CORS 跨域配置
- [x] Vue Router + 权限路由控制（未登录不能访问受保护页面）
- [x] Pinia 管理登录状态
- [x] 首页 / 登录注册 / 业务功能页 / 个人中心 / 管理员后台
- [x] 表单校验、加载提示、消息提示、列表分页

**加分项（全部实现）**
- [x] JWT 无状态登录（simplejwt）
- [x] 文件 / 图片上传（头像、活动封面、通用上传接口）
- [x] ECharts 数据可视化（首页、统计报表、热力图、我的统计）
- [x] 富文本 / Markdown 编辑器（活动描述，marked 实时预览）
- [x] 搜索、模糊查询、筛选、排序（DRF SearchFilter + django-filter + OrderingFilter）
- [x] 评论、点赞、收藏
- [x] 消息通知（审批 / 评论 / 点赞通知，未读角标）
- [x] 导出 Excel（活动数据 openpyxl）
- [x] 权限细粒度控制（管理员 / 学生 / 教师 + `is_organizer` 组织授权 + 对象归属 + 状态机）

**原系统特色功能（迁移并增强）**
- [x] 活动状态机（DRAFT→PENDING→APPROVED→IN_PROGRESS→ENDED 等 9 条白名单流转）
- [x] 时间冲突检测（区间重叠算法）
- [x] 多因子加权智能推荐引擎（容量 0.30 + 设备 0.25 + 冲突 0.30 + 多样性 0.15）
- [x] 资源捆绑（设备绑定 / 出库扣库存 / 归还恢复库存）
- [x] 签到（防重复 + 服务端时间 + 诚信分联动）
- [x] 组织者诚信度体系（爽约 / 取消 / 迟到缺勤扣分、黑名单、排名）
- [x] 审计日志（状态流转双写 + 前后快照）
- [x] 冲突热力图（ECharts heatmap）

## 七、统一返回格式

```json
// 成功
{ "code": 0, "message": "success", "data": { ... } }

// 失败
{ "code": 400, "message": "用户名或密码错误", "data": null }
```

---

## 七、本次业务优化新增接口（P0/P1）

### 7.1 冲突检测与裁决

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/activities/{id}/conflicts/` | 返回该活动的类型化冲突（场地/设备/容量/维护/组织者） |
| POST | `/api/activities/{id}/override/` | 管理员强制通过，body `{reason}` 必填，写审计 |
| GET | `/api/conflict-logs/` | 冲突日志列表，支持 `activity`、`conflict_type`、`resolution_result` 筛选 |
| POST | `/api/conflict-logs/{id}/resolve/` | 裁决冲突，body `{resolution_result: ALLOWED/REJECTED, resolution_strategy, reason}` |

`submit` / `approve` 现在都会返回 `conflict_details`；`approve` 存在未裁决 `ERROR` 时返回 `409`，响应 `data.conflicts` 为冲突列表。

### 7.2 推荐解释

`GET /api/recommend/` 新增：

- `policy=balanced|efficiency|fairness`：三套权重策略；
- 每条结果新增 `factor_contributions`（因子贡献）、`counterfactuals`（反事实建议）；
- 顶层新增 `excluded`（未进入推荐的场地及原因）、`weights`、`policy_label`。

### 7.3 统计口径

- `GET /api/stats/venue-usage/`：场地时间利用率 = 已占用小时 / 08:00-22:00 可开放小时；
- `GET /api/stats/venue-usage/summary/`：汇总口径；
- `GET /api/stats/equipment-usage/`：当前占用率 + 时间利用率；
- 均支持 `start_date` / `end_date`，默认覆盖过去 30 天 + 未来 30 天。

### 7.4 权限与状态约束

- `status` / `approval_remark` 为只读，只能通过状态流转动作修改；
- 只有 `DRAFT/PENDING/REJECTED` 可编辑，只有 `DRAFT` 可删除；已驳回活动可编辑后重新提交；
- 签到只能给自己（管理员或本活动组织者可代签）；使用确认、设备出入库只能由活动组织者或管理员操作。


### 7.5 身份、组织授权与报名

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/users/ledger/import/` | 管理员导入人员台账（CSV/XLSX），字段 identifier/name/person_type/department |
| GET | `/api/users/ledger/` | 查看人员台账（管理员） |
| POST | `/api/users/manage/{id}/grant_organizer/` | 授予组织活动权限，body `{reason}` |
| POST | `/api/users/manage/{id}/revoke_organizer/` | 撤销组织权限，并锁定其草稿 |
| POST | `/api/activities/{id}/register/` | 报名已通过活动；满员返回 400“活动报名已满” |
| POST | `/api/activities/{id}/cancel-registration/` | 取消报名，释放名额 |
| GET | `/api/activities/my_registrations/` | 我的报名列表 |
| GET | `/api/activities/{id}/registrations/` | 活动报名名单（组织者/管理员） |
| POST | `/api/activities/{id}/unlock/` | 管理员接管锁定草稿，解除锁定 |

身份（STUDENT/TEACHER/ADMIN）来自人员台账；`is_organizer` 由管理员单独授予。教师默认不可组织活动，学生/教师被授权后可发布活动；撤销授权后已通过/进行中活动继续走流程，草稿被锁定，管理员可接管。

### 7.6 注册前置条件

注册时 `username` 就是学号/工号，必须能匹配 `PersonLedger` 中的 `identifier + name`；角色从 `person_type` 继承。管理员账号不进入台账，由 `seed` 创建。
