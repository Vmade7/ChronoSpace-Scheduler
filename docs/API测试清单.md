# API 测试清单

测试命令：

```bash
cd backend
DB_ENGINE=sqlite python manage.py test -v 2
```

当前共 49 个测试，全部通过。对应测试文件：

| 模块 | 测试文件 |
|---|---|
| 公共 | `backend/common/tests.py` |
| 用户与认证 | `backend/users/tests.py` |
| 场地/设备/模板 | `backend/resources/tests.py` |
| 活动/审批/冲突/设备 | `backend/activities/tests.py` |
| 推荐 | `backend/recommend/tests.py` |
| 使用确认/爽约 | `backend/integrity/tests.py` |
| 统计/导出 | `backend/stats/tests.py` |
| 审计 | `backend/audit/tests.py` |
| 通知 | `backend/notifications/tests.py` |

## 1. 公共

| API | 测试类/方法 |
|---|---|
| `GET /api/common/health/` | `CommonApiTests.test_health_is_public` |
| `POST /api/common/upload/` | `CommonApiTests.test_upload_requires_login_and_file`、`test_upload_image_and_file`、`test_upload_rejects_unsupported_image_extension` |

## 2. 用户与认证

| API | 测试类/方法 |
|---|---|
| `POST /api/users/register/` | `RoleAndRegistrationTests.test_registration_inherits_role_and_requires_ledger` |
| `POST /api/users/login/` | `AuthAndAdminApiTests.test_login_refresh_logout_and_profile` |
| `POST /api/users/token/refresh/` | 同上 |
| `POST /api/users/logout/` | 同上 |
| `GET/PUT /api/users/profile/` | 同上 |
| `POST /api/users/change-password/` | `AuthAndAdminApiTests.test_change_password` |
| `GET /api/users/verify-email/{token}/` | `RoleAndRegistrationTests.test_email_activation_and_password_reset` |
| `POST /api/users/resend-verification/` | `AuthAndAdminApiTests.test_resend_verification_is_generic` |
| `POST /api/users/password-reset/` | `RoleAndRegistrationTests.test_email_activation_and_password_reset` |
| `POST /api/users/password-reset/{token}/` | 同上 |
| `GET /api/users/manage/` | `AuthAndAdminApiTests.test_admin_user_management_and_actions` |
| `GET/PATCH /api/users/manage/{id}/` | 同上 |
| `POST /api/users/manage/{id}/grant_organizer/` | `AuthAndAdminApiTests.test_grant_and_revoke_organizer` |
| `POST /api/users/manage/{id}/revoke_organizer/` | 同上 |
| `POST /api/users/manage/{id}/assign_role/` | `AuthAndAdminApiTests.test_admin_user_management_and_actions` |
| `POST /api/users/manage/{id}/reset_password/` | 同上 |
| `GET /api/users/ledger/`、`/{id}/` | `AuthAndAdminApiTests.test_ledger_list_detail_and_import` |
| `POST /api/users/ledger/import/` | 同上 |

## 3. 场地/设备/模板

| API | 测试类/方法 |
|---|---|
| `/api/venues/`（GET/POST/GET id/PATCH/DELETE） | `ResourceApiTests.test_venue_crud` |
| `/api/equipment/`（GET/POST/GET id/PATCH/DELETE） | `ResourceApiTests.test_equipment_crud` |
| `/api/bundles/templates/`（GET/POST/GET id/PATCH/DELETE） | `ResourceApiTests.test_bundle_template_crud` |

## 4. 活动、审批、冲突、设备

| API | 测试类/方法 |
|---|---|
| `/api/activities/`（GET/POST/GET id/PATCH/DELETE） | `ActivityApiCoverageTests.test_activity_crud_and_public_list` |
| `GET /api/activities/public/` | 同上 |
| `POST /api/activities/{id}/submit/` | `test_submit_withdraw_cancel_state_log_and_conflicts` |
| `POST /api/activities/{id}/withdraw/` | 同上 |
| `POST /api/activities/{id}/cancel/` | 同上 |
| `GET /api/activities/{id}/state_log/` | 同上 |
| `GET /api/activities/{id}/conflicts/` | 同上 |
| `POST /api/activities/{id}/approve/` | `ActivityConflictTests.test_approval_blocked_by_committed_overlap_and_can_resolve`、`test_two_pending_same_slot_cannot_both_be_approved` |
| `POST /api/activities/{id}/reject/` | `ActivityApiCoverageTests.test_reject_unlock_and_permissions` |
| `POST /api/activities/{id}/override/` | `ActivityConflictTests.test_override_requires_reason_and_logs` |
| `POST /api/activities/{id}/unlock/` | `ActivityApiCoverageTests.test_reject_unlock_and_permissions` |
| `POST /api/conflicts/check/` | `ActivityConflictTests.test_conflict_precheck_excludes_editing_activity` |
| `/api/activities-equipment/`（GET/POST/GET id/PATCH/DELETE） | `ActivityApiCoverageTests.test_activity_equipment_crud_confirm_and_return` |
| `POST /api/activities-equipment/{id}/confirm/` | 同上 |
| `POST /api/activities-equipment/{id}/return_equipment/` | 同上 |
| `/api/conflict-logs/`（GET/GET id） | `ActivityApiCoverageTests.test_conflict_logs_list_detail_and_resolve` |
| `POST /api/conflict-logs/{id}/resolve/` | 同上 |

## 5. 推荐、使用确认、统计、审计、通知

| API | 测试类/方法 |
|---|---|
| `GET /api/recommend/` | `RecommendExplanationTests.test_recommendation_returns_explanation_fields`（权限：`test_recommendation_forbidden_for_non_organizer`） |
| `POST /api/usage/confirm/` | `IntegrityApiCoverageTests.test_usage_confirm_no_show_and_logs` |
| `POST /api/usage/no-show/` | 同上 |
| `GET /api/usage-logs/`、`/{id}/` | 同上 |
| `GET /api/stats/dashboard/` | `StatsApiCoverageTests.test_dashboard_and_my_summary` |
| `GET /api/stats/my-summary/` | 同上 |
| `GET /api/stats/venue-usage/` | `test_usage_and_governance_endpoints` |
| `GET /api/stats/venue-usage/summary/` | 同上 |
| `GET /api/stats/equipment-usage/` | 同上 |
| `GET /api/stats/peak-hours/` | 同上 |
| `GET /api/stats/dept-summary/` | 同上 |
| `GET /api/stats/governance/` | 同上 |
| `GET /api/export/activities/` | `StatsApiCoverageTests.test_excel_exports` |
| `GET /api/export/conflicts/` | 同上 |
| `GET /api/audit/`、`/{id}/` | `AuditApiTests.test_audit_list_and_detail_admin_only` |
| `GET /api/notifications/`、`/{id}/` | `NotificationApiTests.test_list_detail_and_unread_count` |
| `GET /api/notifications/unread_count/` | 同上 |
| `POST /api/notifications/{id}/mark_read/` | `NotificationApiTests.test_mark_read_and_mark_all_read` |
| `POST /api/notifications/mark_all_read/` | 同上 |

> 说明：列表中的“GET/POST/PATCH/DELETE”表示同一资源的 CRUD 路由；测试中均至少覆盖列表、创建、详情、修改、删除中的对应方法。
