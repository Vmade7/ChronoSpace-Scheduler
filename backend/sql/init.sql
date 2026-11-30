-- =====================================================================
-- 《Web 开发技术》课程大作业 —— 校园活动智能管理与资源调度平台
-- 数据库建表 SQL 脚本（MySQL 8.0）
--
-- 说明：
--   1. 本脚本 schema 与 Django 的 models 定义 1:1 对应，可直接导入。
--   2. 推荐方式：`python manage.py migrate` 自动建表；
--      本脚本作为"建表 SQL 脚本"交付物，两者结构一致。
--   3. users 表包含 Django 内置 auth 字段（password/last_login/...）。
--      其余 auth 内置表（auth_group/auth_permission/django_content_type 等）
--      由 `migrate` 自动创建。
--
-- 执行方式：mysql -u root -p < init.sql
-- =====================================================================

CREATE DATABASE IF NOT EXISTS campus_scheduler_web
    DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE campus_scheduler_web;

-- ---------------------------------------------------------------------
-- 1. users（用户表，含 Django auth 字段 + 业务字段）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            BIGINT AUTO_INCREMENT PRIMARY KEY,
    password      VARCHAR(128) NOT NULL,
    last_login    DATETIME(6)  NULL,
    is_superuser  TINYINT(1)   NOT NULL DEFAULT 0,
    username      VARCHAR(150) NOT NULL UNIQUE,
    first_name    VARCHAR(150) NOT NULL DEFAULT '',
    last_name     VARCHAR(150) NOT NULL DEFAULT '',
    email         VARCHAR(254) NOT NULL DEFAULT '',
    is_staff      TINYINT(1)   NOT NULL DEFAULT 0,
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    date_joined   DATETIME(6)  NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'STUDENT' COMMENT 'STUDENT/TEACHER/ADMIN',
    name          VARCHAR(50)  NOT NULL DEFAULT '',
    phone         VARCHAR(20)  NOT NULL DEFAULT '',
    department    VARCHAR(100) NOT NULL DEFAULT '',
    avatar        VARCHAR(100) NULL,
    ledger_id     BIGINT       NULL UNIQUE,
    created_at    DATETIME(6)  NOT NULL,
    updated_at    DATETIME(6)  NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 1.1 person_ledger（人员台账 / 准入白名单）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS person_ledger (
    id           BIGINT AUTO_INCREMENT PRIMARY KEY,
    identifier   VARCHAR(50)  NOT NULL UNIQUE COMMENT '学号/工号',
    name         VARCHAR(50)  NOT NULL,
    person_type  VARCHAR(20)  NOT NULL DEFAULT 'STUDENT' COMMENT 'STUDENT/TEACHER',
    department   VARCHAR(100) NOT NULL DEFAULT '',
    is_active    TINYINT(1)   NOT NULL DEFAULT 1,
    imported_by_id BIGINT     NULL,
    imported_at  DATETIME(6)  NOT NULL,
    updated_at   DATETIME(6)  NOT NULL,
    CONSTRAINT fk_ledger_imported_by FOREIGN KEY (imported_by_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

ALTER TABLE users
    ADD CONSTRAINT fk_users_ledger FOREIGN KEY (ledger_id) REFERENCES person_ledger(id) ON DELETE SET NULL;

-- ---------------------------------------------------------------------
-- 1.2 organizer_grants（组织活动授权）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS organizer_grants (
    id           BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id      BIGINT       NOT NULL UNIQUE,
    status       VARCHAR(20)  NOT NULL DEFAULT 'PENDING' COMMENT 'PENDING/APPROVED/REVOKED',
    granted_by_id BIGINT      NULL,
    granted_at   DATETIME(6)  NULL,
    revoked_at   DATETIME(6)  NULL,
    reason       LONGTEXT     NOT NULL,
    updated_at   DATETIME(6)  NOT NULL,
    CONSTRAINT fk_grant_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_grant_by FOREIGN KEY (granted_by_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 2. venues（场地表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS venues (
    id                 BIGINT AUTO_INCREMENT PRIMARY KEY,
    name               VARCHAR(100) NOT NULL,
    code               VARCHAR(50)  NULL UNIQUE,
    type               VARCHAR(50)  NOT NULL COMMENT 'CLASSROOM/AUDITORIUM/PLAYGROUND/MEETING_ROOM',
    capacity           INT          NOT NULL DEFAULT 0,
    location           VARCHAR(200) NOT NULL DEFAULT '',
    has_projector      TINYINT(1)   NOT NULL DEFAULT 0,
    has_sound          TINYINT(1)   NOT NULL DEFAULT 0,
    has_ac             TINYINT(1)   NOT NULL DEFAULT 0,
    has_microphone     TINYINT(1)   NOT NULL DEFAULT 0,
    status             VARCHAR(20)  NOT NULL DEFAULT 'AVAILABLE' COMMENT 'AVAILABLE/MAINTENANCE/OCCUPIED',
    status_updated_at  DATETIME(6)  NULL,
    maintenance_reason LONGTEXT     NOT NULL,
    created_at         DATETIME(6)  NOT NULL,
    updated_at         DATETIME(6)  NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 3. equipment（设备表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS equipment (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    code            VARCHAR(50)  NULL UNIQUE,
    type            VARCHAR(50)  NOT NULL COMMENT 'PROJECTOR/SOUND_SYSTEM/MICROPHONE/COMPUTER/OTHER',
    total_count     INT          NOT NULL DEFAULT 0,
    available_count INT          NOT NULL DEFAULT 0,
    location        VARCHAR(200) NOT NULL DEFAULT '',
    status          VARCHAR(20)  NOT NULL DEFAULT 'AVAILABLE' COMMENT 'AVAILABLE/MAINTENANCE/LOST',
    created_at      DATETIME(6)  NOT NULL,
    updated_at      DATETIME(6)  NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 4. activities（活动表，含状态机）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS activities (
    id               BIGINT AUTO_INCREMENT PRIMARY KEY,
    name             VARCHAR(200) NOT NULL,
    type             VARCHAR(50)  NOT NULL COMMENT 'LECTURE/CLUB/SPORTS/ART/MEETING/OTHER',
    venue_id         BIGINT       NULL,
    date             DATE         NOT NULL,
    start_time       TIME(6)      NOT NULL,
    end_time         TIME(6)      NOT NULL,
    attendees        INT          NOT NULL DEFAULT 0,
    organizer_id     BIGINT       NOT NULL,
    contact_name     VARCHAR(50)  NOT NULL DEFAULT '',
    contact_phone    VARCHAR(20)  NOT NULL DEFAULT '',
    description      LONGTEXT     NOT NULL,
    cover            VARCHAR(100) NULL,
    status           VARCHAR(20)  NOT NULL DEFAULT 'DRAFT' COMMENT 'DRAFT/PENDING/APPROVED/REJECTED/IN_PROGRESS/ENDED/CANCELLED/WITHDRAWN',
    state_updated_at DATETIME(6)  NULL,
    credit_hours     DECIMAL(3,1) NOT NULL DEFAULT 0,
    priority         INT          NOT NULL DEFAULT 0,
    approval_remark  LONGTEXT     NOT NULL,
    registration_required TINYINT(1) NOT NULL DEFAULT 1,
    registration_deadline DATETIME(6) NULL,
    is_locked        TINYINT(1)   NOT NULL DEFAULT 0,
    locked_reason    LONGTEXT     NOT NULL,
    created_at       DATETIME(6)  NOT NULL,
    updated_at       DATETIME(6)  NOT NULL,
    CONSTRAINT fk_activities_venue FOREIGN KEY (venue_id) REFERENCES venues(id) ON DELETE SET NULL,
    CONSTRAINT fk_activities_organizer FOREIGN KEY (organizer_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX idx_activities_venue_date ON activities (venue_id, date);

-- ---------------------------------------------------------------------
-- 4.1 activity_registrations（活动报名）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS activity_registrations (
    id           BIGINT AUTO_INCREMENT PRIMARY KEY,
    activity_id  BIGINT      NOT NULL,
    user_id      BIGINT      NOT NULL,
    status       VARCHAR(20) NOT NULL DEFAULT 'REGISTERED' COMMENT 'REGISTERED/CANCELLED',
    cancelled_at DATETIME(6) NULL,
    created_at   DATETIME(6) NOT NULL,
    updated_at   DATETIME(6) NOT NULL,
    CONSTRAINT fk_reg_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    CONSTRAINT fk_reg_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT unique_activity_registration UNIQUE (activity_id, user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX idx_reg_activity_status ON activity_registrations (activity_id, status);
CREATE INDEX idx_reg_user_status ON activity_registrations (user_id, status);

-- ---------------------------------------------------------------------
-- 5. activity_equipment（活动-设备关联表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS activity_equipment (
    id           BIGINT AUTO_INCREMENT PRIMARY KEY,
    activity_id  BIGINT      NOT NULL,
    equipment_id BIGINT      NOT NULL,
    quantity     INT         NOT NULL DEFAULT 1,
    status       VARCHAR(20) NOT NULL DEFAULT 'PENDING' COMMENT 'PENDING/CONFIRMED/RETURNED',
    created_at   DATETIME(6) NOT NULL,
    updated_at   DATETIME(6) NOT NULL,
    CONSTRAINT fk_ae_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    CONSTRAINT fk_ae_equipment FOREIGN KEY (equipment_id) REFERENCES equipment(id) ON DELETE CASCADE,
    CONSTRAINT unique_activity_equipment UNIQUE (activity_id, equipment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 6. bundle_templates（捆绑模板表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS bundle_templates (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    venue_type  VARCHAR(50)  NOT NULL DEFAULT '',
    item_type   VARCHAR(20)  NOT NULL DEFAULT 'EQUIPMENT',
    item_id     BIGINT       NOT NULL,
    quantity    INT          NOT NULL DEFAULT 1,
    is_required TINYINT(1)   NOT NULL DEFAULT 0,
    created_at  DATETIME(6)  NOT NULL,
    updated_at  DATETIME(6)  NOT NULL,
    CONSTRAINT fk_bt_equipment FOREIGN KEY (item_id) REFERENCES equipment(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 7. audit_logs（审计日志表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_logs (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    operator        VARCHAR(50) NOT NULL,
    operation       VARCHAR(50) NOT NULL COMMENT 'CREATE/UPDATE/DELETE/APPROVE/REJECT/CANCEL/CHECKIN/OVERRIDE/RESOLVE',
    target_type     VARCHAR(50) NOT NULL DEFAULT '' COMMENT 'ACTIVITY/VENUE/EQUIPMENT/USER',
    target_id       BIGINT      NULL,
    before_snapshot JSON        NULL,
    after_snapshot  JSON        NULL,
    ip_address      VARCHAR(50) NOT NULL DEFAULT '',
    created_at      DATETIME(6) NOT NULL,
    updated_at      DATETIME(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX idx_audit_operator ON audit_logs (operator);
CREATE INDEX idx_audit_operation ON audit_logs (operation);

-- ---------------------------------------------------------------------
-- 8. venue_usage_logs（场地使用确认记录表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS venue_usage_logs (
    id                BIGINT AUTO_INCREMENT PRIMARY KEY,
    activity_id       BIGINT      NOT NULL,
    venue_id          BIGINT      NOT NULL,
    organizer_id      BIGINT      NOT NULL,
    confirmed_at      DATETIME(6) NULL,
    status            VARCHAR(20) NOT NULL DEFAULT 'PENDING' COMMENT 'PENDING/CONFIRMED/NO_SHOW',
    no_show_reason    LONGTEXT    NOT NULL,
    actual_start_time DATETIME(6) NULL,
    actual_end_time   DATETIME(6) NULL,
    created_at        DATETIME(6) NOT NULL,
    updated_at        DATETIME(6) NOT NULL,
    CONSTRAINT fk_vul_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    CONSTRAINT fk_vul_venue FOREIGN KEY (venue_id) REFERENCES venues(id) ON DELETE CASCADE,
    CONSTRAINT fk_vul_organizer FOREIGN KEY (organizer_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 9. org_integrity_records（组织者诚信记录表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org_integrity_records (
    id                    BIGINT AUTO_INCREMENT PRIMARY KEY,
    organizer_id          BIGINT        NOT NULL UNIQUE,
    total_bookings        INT           NOT NULL DEFAULT 0,
    total_no_shows        INT           NOT NULL DEFAULT 0,
    total_cancellations   INT           NOT NULL DEFAULT 0,
    cancel_rate           DECIMAL(5,4)  NOT NULL DEFAULT 0,
    on_time_confirm_rate  DECIMAL(5,4)  NOT NULL DEFAULT 0,
    integrity_score       INT           NOT NULL DEFAULT 100,
    rank                  INT           NULL,
    is_blacklisted        TINYINT(1)    NOT NULL DEFAULT 0,
    max_booking_limit     INT           NOT NULL DEFAULT 5,
    last_calculated_at    DATETIME(6)   NULL,
    created_at            DATETIME(6)   NOT NULL,
    updated_at            DATETIME(6)   NOT NULL,
    CONSTRAINT fk_oir_organizer FOREIGN KEY (organizer_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 10. activity_state_history（活动状态流转历史表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS activity_state_history (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    activity_id BIGINT      NOT NULL,
    from_status VARCHAR(20) NOT NULL DEFAULT '',
    to_status   VARCHAR(20) NOT NULL,
    operator    VARCHAR(50) NOT NULL,
    remark      LONGTEXT    NOT NULL,
    created_at  DATETIME(6) NOT NULL,
    updated_at  DATETIME(6) NOT NULL,
    CONSTRAINT fk_ash_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE INDEX idx_ash_activity ON activity_state_history (activity_id, created_at);

-- ---------------------------------------------------------------------
-- 11. conflict_resolution_logs（冲突解决日志表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS conflict_resolution_logs (
    id                        BIGINT AUTO_INCREMENT PRIMARY KEY,
    activity_id               BIGINT      NOT NULL,
    conflict_with_activity_id BIGINT      NULL,
    conflict_type             VARCHAR(40) NOT NULL DEFAULT '',
    severity                  VARCHAR(20) NOT NULL DEFAULT '',
    resolution_strategy       VARCHAR(50) NOT NULL COMMENT 'PRIORITY/FIRST_COME/MANUAL_REVIEW',
    resolution_result         VARCHAR(20) NOT NULL COMMENT 'ALLOWED/REJECTED/PENDING_MANUAL',
    reason                    LONGTEXT    NOT NULL,
    resolved_by               VARCHAR(50) NOT NULL DEFAULT '',
    created_at                DATETIME(6) NOT NULL,
    updated_at                DATETIME(6) NOT NULL,
    CONSTRAINT fk_crl_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    CONSTRAINT fk_crl_conflict FOREIGN KEY (conflict_with_activity_id) REFERENCES activities(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 12. check_in_records（签到记录表）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS check_in_records (
    id             BIGINT AUTO_INCREMENT PRIMARY KEY,
    activity_id    BIGINT      NOT NULL,
    user_id        BIGINT      NOT NULL,
    check_in_time  DATETIME(6) NOT NULL,
    status         VARCHAR(20) NOT NULL DEFAULT 'on-time' COMMENT 'on-time/late/absent',
    created_at     DATETIME(6) NOT NULL,
    updated_at     DATETIME(6) NOT NULL,
    CONSTRAINT fk_cir_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    CONSTRAINT fk_cir_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT unique_checkin UNIQUE (activity_id, user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 13. comments（评论表 —— 加分项）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS comments (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    activity_id BIGINT      NOT NULL,
    user_id     BIGINT      NOT NULL,
    content     LONGTEXT    NOT NULL,
    created_at  DATETIME(6) NOT NULL,
    updated_at  DATETIME(6) NOT NULL,
    CONSTRAINT fk_comment_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    CONSTRAINT fk_comment_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 14. likes（点赞表 —— 加分项）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS likes (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    activity_id BIGINT      NOT NULL,
    user_id     BIGINT      NOT NULL,
    created_at  DATETIME(6) NOT NULL,
    updated_at  DATETIME(6) NOT NULL,
    CONSTRAINT fk_like_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    CONSTRAINT fk_like_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT unique_like UNIQUE (activity_id, user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 15. favorites（收藏表 —— 加分项）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS favorites (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    activity_id BIGINT      NOT NULL,
    user_id     BIGINT      NOT NULL,
    created_at  DATETIME(6) NOT NULL,
    updated_at  DATETIME(6) NOT NULL,
    CONSTRAINT fk_fav_activity FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE,
    CONSTRAINT fk_fav_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT unique_favorite UNIQUE (activity_id, user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 16. notifications（消息通知表 —— 加分项）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id         BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id    BIGINT       NOT NULL,
    type       VARCHAR(20)  NOT NULL DEFAULT 'SYSTEM' COMMENT 'APPROVAL/COMMENT/LIKE/SYSTEM',
    title      VARCHAR(200) NOT NULL,
    content    LONGTEXT     NOT NULL,
    is_read    TINYINT(1)   NOT NULL DEFAULT 0,
    created_at DATETIME(6)  NOT NULL,
    updated_at DATETIME(6)  NOT NULL,
    CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ---------------------------------------------------------------------
-- 初始数据（示例场地 / 设备）
-- ---------------------------------------------------------------------
INSERT INTO venues (name, code, type, capacity, location, has_projector, has_sound, has_ac, has_microphone, status, maintenance_reason, created_at, updated_at) VALUES
('博学楼101', 'V001', 'CLASSROOM', 60, '博学楼1层', 1, 0, 1, 0, 'AVAILABLE', '', NOW(6), NOW(6)),
('博学楼201', 'V002', 'CLASSROOM', 80, '博学楼2层', 1, 1, 1, 1, 'AVAILABLE', '', NOW(6), NOW(6)),
('图书馆报告厅', 'V003', 'AUDITORIUM', 300, '图书馆东侧', 1, 1, 1, 1, 'AVAILABLE', '', NOW(6), NOW(6)),
('大学生活动中心', 'V004', 'MEETING_ROOM', 120, '活动中心3层', 1, 1, 1, 1, 'AVAILABLE', '', NOW(6), NOW(6)),
('田径场', 'V005', 'PLAYGROUND', 1000, '东校区', 0, 1, 0, 0, 'AVAILABLE', '', NOW(6), NOW(6));

INSERT INTO equipment (name, code, type, total_count, available_count, location, status, created_at, updated_at) VALUES
('便携投影仪', 'E001', 'PROJECTOR', 10, 10, '设备库房A', 'AVAILABLE', NOW(6), NOW(6)),
('音响系统', 'E002', 'SOUND_SYSTEM', 8, 8, '设备库房A', 'AVAILABLE', NOW(6), NOW(6)),
('无线麦克风', 'E003', 'MICROPHONE', 20, 20, '设备库房B', 'AVAILABLE', NOW(6), NOW(6)),
('笔记本电脑', 'E004', 'COMPUTER', 15, 15, '设备库房B', 'AVAILABLE', NOW(6), NOW(6));

-- 说明：管理员账号通过 `python manage.py createsuperuser` 创建，
--       或运行 `python manage.py seed` 自动生成 admin/admin123 与示例数据。
