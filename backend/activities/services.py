"""活动状态机 + 冲突检测入口。

冲突检测的详细实现已拆分到 activities/conflicts.py：
- 类型化冲突（场地/设备/容量/维护/组织者）
- 冲突裁决日志
- 兼容旧接口的 find_conflicts/check_activity_conflict

本文件只保留状态机与编辑/删除守卫，避免业务逻辑散落在视图里。
"""
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from activities.conflicts import (  # noqa: F401  (re-export for backward compatibility)
    find_conflicts,
    check_activity_conflict,
    detect_conflicts,
    blocking_conflicts,
    conflicts_to_activities,
    log_conflicts,
    time_overlaps,
)
from activities.models import Activity, ActivityEquipment, ActivityStateHistory
from audit.services import log as audit_log

# 状态 -> 审计操作类型映射
_STATUS_AUDIT_OPERATION = {
    Activity.STATUS_APPROVED: 'APPROVE',
    Activity.STATUS_REJECTED: 'REJECT',
    Activity.STATUS_CANCELLED: 'CANCEL',
    Activity.STATUS_PENDING: 'UPDATE',
    Activity.STATUS_WITHDRAWN: 'UPDATE',
    Activity.STATUS_IN_PROGRESS: 'UPDATE',
    Activity.STATUS_ENDED: 'UPDATE',
}

# 合法流转路径（白名单）：其余组合一律拦截
VALID_TRANSITIONS = {
    (Activity.STATUS_DRAFT, Activity.STATUS_PENDING),       # 草稿 -> 待审批（提交审核）
    (Activity.STATUS_PENDING, Activity.STATUS_APPROVED),    # 待审批 -> 已通过
    (Activity.STATUS_DRAFT, Activity.STATUS_CANCELLED),     # 草稿 -> 取消
    (Activity.STATUS_PENDING, Activity.STATUS_REJECTED),    # 待审批 -> 驳回
    (Activity.STATUS_PENDING, Activity.STATUS_WITHDRAWN),   # 待审批 -> 撤回
    (Activity.STATUS_PENDING, Activity.STATUS_CANCELLED),   # 待审批 -> 取消
    (Activity.STATUS_APPROVED, Activity.STATUS_CANCELLED),  # 已通过 -> 取消
    (Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS),  # 已通过 -> 进行中（确认使用后开始）
    (Activity.STATUS_APPROVED, Activity.STATUS_ENDED),      # 已通过 -> 已结束（到结束时间未确认使用，自动完结）
    (Activity.STATUS_IN_PROGRESS, Activity.STATUS_ENDED),   # 进行中 -> 已结束（到结束时间自动完结）
    (Activity.STATUS_REJECTED, Activity.STATUS_DRAFT),      # 已驳回 -> 回到草稿修改
}

# 只有这两个状态允许改时间/场地/设备；已通过后要改必须先撤回或走变更审批
EDITABLE_STATUSES = (Activity.STATUS_DRAFT, Activity.STATUS_PENDING, Activity.STATUS_REJECTED)
DELETABLE_STATUSES = (Activity.STATUS_DRAFT,)


def is_valid_transition(from_status: str, to_status: str) -> bool:
    return (from_status, to_status) in VALID_TRANSITIONS


def can_edit(activity: Activity, user=None) -> bool:
    """管理员可接管锁定草稿；普通组织者被锁定后不能再编辑。"""
    if user is not None and getattr(user, 'is_admin', False):
        return activity.status in EDITABLE_STATUSES
    if activity.is_locked:
        return False
    if user is not None and not getattr(user, 'is_organizer', False):
        return False
    return activity.status in EDITABLE_STATUSES


def can_delete(activity: Activity, user=None) -> bool:
    if user is not None and getattr(user, 'is_admin', False):
        return activity.status in DELETABLE_STATUSES
    if activity.is_locked:
        return False
    if user is not None and not getattr(user, 'is_organizer', False):
        return False
    return activity.status in DELETABLE_STATUSES


@transaction.atomic
def transition(activity: Activity, to_status: str, operator: str, remark: str = ''):
    """执行状态流转（双写策略：更新主表 + 记录历史 + 审计）。

    返回 (success, message)。不合法时返回 (False, 原因)。
    """
    # 行锁：避免两个管理员同时审批同一活动时都基于旧状态通过
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    from_status = locked.status
    if not is_valid_transition(from_status, to_status):
        return False, f'非法状态流转：{from_status} -> {to_status}'

    locked.status = to_status
    locked.state_updated_at = timezone.now()
    locked.save(update_fields=['status', 'state_updated_at', 'updated_at'])
    # 同步调用方传入的对象，后续通知/审计/设备释放能拿到新状态
    activity.status = to_status
    activity.state_updated_at = locked.state_updated_at

    ActivityStateHistory.objects.create(
        activity=locked,
        from_status=from_status,
        to_status=to_status,
        operator=operator or '系统',
        remark=remark,
    )

    # 同步写入审计日志（操作追溯链）
    audit_log(
        operator=operator or '系统',
        operation=_STATUS_AUDIT_OPERATION.get(to_status, 'UPDATE'),
        target_type='ACTIVITY',
        target_id=activity.id,
        before={'status': from_status},
        after={'status': to_status},
    )
    return True, f'活动状态已从【{from_status}】变更为【{to_status}】'


@transaction.atomic
def release_confirmed_equipment(activity):
    """活动取消/完结时归还未归还的设备，恢复库存，避免库存永久占用。"""
    from resources.models import Equipment

    rows = ActivityEquipment.objects.select_for_update().filter(
        activity=activity, status=ActivityEquipment.STATUS_CONFIRMED,
    )
    for row in rows:
        equipment = Equipment.objects.select_for_update().get(pk=row.equipment_id)
        equipment.available_count = min(
            equipment.total_count, equipment.available_count + row.quantity,
        )
        equipment.save(update_fields=['available_count', 'updated_at'])
        row.status = ActivityEquipment.STATUS_RETURNED
        row.save(update_fields=['status', 'updated_at'])
def auto_complete_due_activities(now=None):
    """到结束时间后自动完结并释放资源：
    - 进行中 -> 已结束（正常完成，归还设备）；
    - 已通过但到点未确认使用 -> 已结束并标记爽约（归还设备）。

    返回本次完结的活动数量。可被管理命令（cron）或读取活动列表时惰性触发。
    """
    from integrity.models import VenueUsageLog

    now = now or timezone.now()
    today = now.date()
    now_time = now.time()

    qs = Activity.objects.filter(
        status__in=[Activity.STATUS_IN_PROGRESS, Activity.STATUS_APPROVED],
    ).filter(
        Q(date__lt=today) | (Q(date=today) & Q(end_time__lte=now_time))
    )

    completed = 0
    for activity in qs:
        if activity.status == Activity.STATUS_APPROVED and activity.venue_id:
            # 已通过但到结束时间仍未确认使用 -> 自动标记爽约
            log, _ = VenueUsageLog.objects.get_or_create(
                activity=activity,
                defaults={'venue': activity.venue, 'organizer': activity.organizer},
            )
            if log.status == VenueUsageLog.STATUS_PENDING:
                log.status = VenueUsageLog.STATUS_NO_SHOW
                log.no_show_reason = '超时未确认使用'
                log.save(update_fields=['status', 'no_show_reason', 'updated_at'])

        ok, _ = transition(activity, Activity.STATUS_ENDED, '系统')
        if ok:
            release_confirmed_equipment(activity)
            completed += 1
    return completed
