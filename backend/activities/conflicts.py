"""类型化冲突检测。

把原来“同场地时间重叠”扩展成可解释的冲突对象：
- VENUE_OVERLAP      同场地时间重叠
- EQUIPMENT_SHORTAGE 同时段设备占用超过总量
- CAPACITY_EXCEEDED  人数超过场地容量
- VENUE_MAINTENANCE  场地维护中
- ORGANIZER_OVERLAP  同一组织者同时段多个活动

约定：
- ERROR   阻断审批，必须先裁决/改期/改场地
- WARNING 允许提交与审批，但必须在审批页可见
- INFO    提示信息
"""
from __future__ import annotations

from typing import Iterable, Optional

from django.db.models import Q, Sum

from activities.models import Activity, ActivityEquipment, ConflictResolutionLog
from resources.models import Equipment, Venue

SEVERITY_ERROR = 'ERROR'
SEVERITY_WARNING = 'WARNING'
SEVERITY_INFO = 'INFO'

ACTIVE_STATUSES = (
    Activity.STATUS_PENDING,
    Activity.STATUS_APPROVED,
    Activity.STATUS_IN_PROGRESS,
)

# 已经成为“既定事实”的状态：与它们冲突是硬冲突
COMMITTED_STATUSES = (
    Activity.STATUS_APPROVED,
    Activity.STATUS_IN_PROGRESS,
)

TERMINAL_STATUSES = (
    Activity.STATUS_CANCELLED,
    Activity.STATUS_REJECTED,
    Activity.STATUS_WITHDRAWN,
    Activity.STATUS_ENDED,
)

SEVERITY_ORDER = {SEVERITY_ERROR: 0, SEVERITY_WARNING: 1, SEVERITY_INFO: 2}


def time_overlaps(s1, e1, s2, e2) -> bool:
    """两个时间区间 [s1,e1] 与 [s2,e2] 是否重叠。"""
    if s1 is None or e1 is None or s2 is None or e2 is None:
        return False
    return s1 < e2 and e1 > s2


def find_conflicts(venue_id, date, start_time, end_time, exclude_activity_id=None):
    """兼容旧接口：只做同场地时间重叠，返回 Activity 列表。

    DRAFT 不参与冲突（草稿还没有提交），PENDING/APPROVED/IN_PROGRESS 参与。
    """
    if not venue_id or not date or not start_time or not end_time:
        return []
    qs = Activity.objects.filter(
        venue_id=venue_id,
        date=date,
        status__in=ACTIVE_STATUSES,
    ).exclude(status__in=TERMINAL_STATUSES)
    if exclude_activity_id:
        qs = qs.exclude(id=exclude_activity_id)

    return [a for a in qs.select_related('organizer', 'venue')
            if time_overlaps(start_time, end_time, a.start_time, a.end_time)]


def check_activity_conflict(activity: Activity, exclude_activity_id=None):
    """兼容旧接口：对单个活动做同场地冲突检测，返回 Activity 列表。"""
    if activity.venue_id is None:
        return []
    return find_conflicts(
        activity.venue_id, activity.date, activity.start_time, activity.end_time,
        exclude_activity_id=exclude_activity_id or activity.pk,
    )


def _activity_label(activity: Activity) -> str:
    return f'《{activity.name}》'


def _base_evidence(activity: Activity) -> dict:
    return {
        'date': str(activity.date) if activity.date else '',
        'start': activity.start_time.strftime('%H:%M') if activity.start_time else '',
        'end': activity.end_time.strftime('%H:%M') if activity.end_time else '',
    }


def _resolved_log(activity: Activity, conflict_type: str, other_id: Optional[int]):
    """查找是否已经有人把这条冲突裁决为 ALLOWED。"""
    if not activity.pk:
        return None
    return (
        ConflictResolutionLog.objects
        .filter(
            activity_id=activity.pk,
            conflict_type=conflict_type,
            conflict_with_activity_id=other_id,
            resolution_result=ConflictResolutionLog.RESULT_ALLOWED,
        )
        .order_by('-created_at')
        .first()
    )


def _pending_log(activity: Activity, conflict_type: str, other_id: Optional[int]):
    """查找提交时写入的待裁决日志，方便前端拿到 log_id 去裁决。"""
    if not activity.pk:
        return None
    return (
        ConflictResolutionLog.objects
        .filter(
            activity_id=activity.pk,
            conflict_type=conflict_type,
            conflict_with_activity_id=other_id,
            resolution_result=ConflictResolutionLog.RESULT_PENDING_MANUAL,
        )
        .order_by('-created_at')
        .first()
    )


def _decorate(activity: Activity, conflict: dict) -> dict:
    """补上是否已裁决、对应日志 id，方便前端直接调用裁决接口。"""
    other_id = conflict.get('conflict_activity_id')
    resolved = _resolved_log(activity, conflict['type'], other_id)
    pending = _pending_log(activity, conflict['type'], other_id)
    conflict['resolved'] = bool(resolved)
    conflict['resolved_log_id'] = resolved.id if resolved else None
    conflict['log_id'] = pending.id if pending else (resolved.id if resolved else None)
    return conflict


def _is_earlier_request(other: Activity, activity: Activity) -> bool:
    """同一时段的两个待审批申请，谁的提交时间更早。"""
    if not activity.pk or not other.pk:
        return False
    if other.created_at == activity.created_at:
        return other.pk < activity.pk
    return other.created_at < activity.created_at


def _venue_conflicts(activity: Activity, exclude_activity_id=None, for_approval=False) -> list[dict]:
    conflicts: list[dict] = []
    if not activity.venue_id or not activity.date or not activity.start_time or not activity.end_time:
        return conflicts

    venue = activity.venue
    if venue is None:
        return conflicts

    if venue.status != Venue.STATUS_AVAILABLE:
        conflicts.append({
            'type': 'VENUE_MAINTENANCE',
            'severity': SEVERITY_ERROR,
            'message': f'场地【{venue.name}】当前状态为“{venue.get_status_display()}”，不可预约',
            'activity_id': activity.pk,
            'conflict_activity_id': None,
            'conflict_activity_name': '',
            'evidence': _base_evidence(activity),
            'suggestion': '请更换为可用场地，或等待场地恢复可用',
        })

    if venue.capacity and activity.attendees and activity.attendees > venue.capacity:
        conflicts.append({
            'type': 'CAPACITY_EXCEEDED',
            'severity': SEVERITY_ERROR,
            'message': f'预计人数 {activity.attendees} 超过场地容量 {venue.capacity}',
            'activity_id': activity.pk,
            'conflict_activity_id': None,
            'conflict_activity_name': '',
            'evidence': {
                **_base_evidence(activity),
                'attendees': activity.attendees,
                'capacity': venue.capacity,
            },
            'suggestion': f'请将人数控制在 {venue.capacity} 人以内，或更换更大场地',
        })

    for other in find_conflicts(
        activity.venue_id, activity.date, activity.start_time, activity.end_time,
        exclude_activity_id=exclude_activity_id or activity.pk,
    ):
        severity = SEVERITY_ERROR if other.status in COMMITTED_STATUSES else SEVERITY_WARNING
        code = ''
        message = f'与{_activity_label(other)}在 {other.start_time.strftime("%H:%M")}-{other.end_time.strftime("%H:%M")} 时间重叠'
        if (for_approval and other.status == Activity.STATUS_PENDING
                and _is_earlier_request(other, activity)):
            severity = SEVERITY_ERROR
            code = 'PENDING_COMPETITION'
            message = f'存在更早的待审批申请{_activity_label(other)}，请先处理该申请或驳回本活动'
        conflicts.append({
            'type': 'VENUE_OVERLAP',
            'code': code,
            'severity': severity,
            'message': message,
            'activity_id': activity.pk,
            'conflict_activity_id': other.pk,
            'conflict_activity_name': other.name,
            'evidence': {
                **_base_evidence(activity),
                'other_status': other.status,
                'other_start': other.start_time.strftime('%H:%M'),
                'other_end': other.end_time.strftime('%H:%M'),
                'other_organizer': other.organizer.name or other.organizer.username,
            },
            'suggestion': '请改期、缩短时长，或更换场地',
        })
    return conflicts


def _organizer_conflicts(activity: Activity, exclude_activity_id=None, for_approval=False) -> list[dict]:
    conflicts: list[dict] = []
    if not activity.organizer_id or not activity.date or not activity.start_time or not activity.end_time:
        return conflicts

    qs = Activity.objects.filter(
        organizer_id=activity.organizer_id,
        date=activity.date,
        status__in=ACTIVE_STATUSES,
    ).exclude(pk=exclude_activity_id or activity.pk).select_related('venue')

    for other in qs:
        if not time_overlaps(activity.start_time, activity.end_time, other.start_time, other.end_time):
            continue
        severity = SEVERITY_ERROR if other.status in COMMITTED_STATUSES else SEVERITY_WARNING
        code = ''
        message = f'组织者同时段已有{_activity_label(other)}'
        if (for_approval and other.status == Activity.STATUS_PENDING
                and _is_earlier_request(other, activity)):
            severity = SEVERITY_ERROR
            code = 'PENDING_COMPETITION'
            message = f'存在更早的待审批申请{_activity_label(other)}，请先处理该申请或驳回本活动'
        conflicts.append({
            'type': 'ORGANIZER_OVERLAP',
            'code': code,
            'severity': severity,
            'message': message,
            'activity_id': activity.pk,
            'conflict_activity_id': other.pk,
            'conflict_activity_name': other.name,
            'evidence': {
                **_base_evidence(activity),
                'other_status': other.status,
                'other_venue': other.venue.name if other.venue else '',
                'other_start': other.start_time.strftime('%H:%M'),
                'other_end': other.end_time.strftime('%H:%M'),
            },
            'suggestion': '请调整其中一场活动的时间，或委托他人组织',
        })
    return conflicts


def equipment_reserved_quantity(equipment_id, date, start_time, end_time,
                                exclude_activity_id=None):
    """统计同一时段已被 PENDING/CONFIRMED 占用的设备数量。"""
    if not date or not start_time or not end_time:
        return 0
    qs = ActivityEquipment.objects.filter(
        equipment_id=equipment_id,
        status__in=[ActivityEquipment.STATUS_PENDING, ActivityEquipment.STATUS_CONFIRMED],
        activity__date=date,
        activity__start_time__lt=end_time,
        activity__end_time__gt=start_time,
    ).exclude(activity__status__in=TERMINAL_STATUSES)
    if exclude_activity_id:
        qs = qs.exclude(activity_id=exclude_activity_id)
    total = qs.aggregate(total=Sum('quantity'))['total']
    return int(total or 0)


def _equipment_conflicts(activity: Activity, exclude_activity_id=None) -> list[dict]:
    conflicts: list[dict] = []
    if not activity.pk:
        return conflicts

    rows = activity.activity_equipment.select_related('equipment').all()
    for row in rows:
        equipment = row.equipment
        if equipment.status != Equipment.STATUS_AVAILABLE:
            conflicts.append({
                'type': 'EQUIPMENT_SHORTAGE',
                'severity': SEVERITY_ERROR,
                'message': f'设备【{equipment.name}】当前状态为“{equipment.get_status_display()}”',
                'activity_id': activity.pk,
                'conflict_activity_id': None,
                'conflict_activity_name': '',
                'evidence': {
                    **_base_evidence(activity),
                    'equipment_id': equipment.pk,
                    'equipment_name': equipment.name,
                    'requested': row.quantity,
                },
                'suggestion': '请更换可用设备，或移除该设备申请',
            })
            continue

        reserved = equipment_reserved_quantity(
            equipment.pk, activity.date, activity.start_time, activity.end_time,
            exclude_activity_id=exclude_activity_id or activity.pk,
        )
        if reserved + row.quantity > equipment.total_count:
            conflicts.append({
                'type': 'EQUIPMENT_SHORTAGE',
                'severity': SEVERITY_ERROR,
                'message': f'设备【{equipment.name}】同时段不足：已占用 {reserved}，本活动申请 {row.quantity}，总量 {equipment.total_count}',
                'activity_id': activity.pk,
                'conflict_activity_id': None,
                'conflict_activity_name': '',
                'evidence': {
                    **_base_evidence(activity),
                    'equipment_id': equipment.pk,
                    'equipment_name': equipment.name,
                    'reserved': reserved,
                    'requested': row.quantity,
                    'total': equipment.total_count,
                },
                'suggestion': f'请将申请数量降到 {max(equipment.total_count - reserved, 0)} 以内，或改期/更换设备',
            })
    return conflicts


def detect_conflicts(activity: Activity, include_equipment: bool = True,
                     exclude_activity_id=None, for_approval: bool = False) -> list[dict]:
    """返回类型化冲突列表（已排序，严重级别高的在前）。

    activity 可以是未保存对象（用于冲突预检），此时依赖 pk 的设备/日志检查会自动跳过。
    """
    conflicts = []
    conflicts.extend(_venue_conflicts(activity, exclude_activity_id, for_approval))
    conflicts.extend(_organizer_conflicts(activity, exclude_activity_id, for_approval))
    if include_equipment:
        conflicts.extend(_equipment_conflicts(activity, exclude_activity_id))

    # 补 resolved / log_id，并按严重级别排序
    conflicts = [_decorate(activity, c) for c in conflicts]
    # 同一对活动/同一类型只保留一条，避免重复日志
    unique = {}
    for c in conflicts:
        key = (c['type'], c.get('conflict_activity_id'))
        if key not in unique:
            unique[key] = c
    result = list(unique.values())
    result.sort(key=lambda x: (SEVERITY_ORDER.get(x['severity'], 9), x['type']))
    return result


def blocking_conflicts(conflicts: Iterable[dict]) -> list[dict]:
    """未裁决的 ERROR 级冲突。"""
    return [c for c in conflicts
            if c.get('severity') == SEVERITY_ERROR and not c.get('resolved')]


def conflict_activity_ids(conflicts: Iterable[dict]) -> list[int]:
    ids = []
    for c in conflicts:
        cid = c.get('conflict_activity_id')
        if cid and cid not in ids:
            ids.append(cid)
    return ids


def conflicts_to_activities(conflicts: Iterable[dict]) -> list[Activity]:
    """兼容旧前端：把冲突详情还原成 Activity 列表。"""
    ids = conflict_activity_ids(conflicts)
    if not ids:
        return []
    rows = {a.pk: a for a in Activity.objects.filter(pk__in=ids).select_related('venue', 'organizer')}
    return [rows[i] for i in ids if i in rows]


def log_conflicts(activity: Activity, conflicts: Iterable[dict],
                  result: str = ConflictResolutionLog.RESULT_PENDING_MANUAL,
                  strategy: str = ConflictResolutionLog.STRATEGY_MANUAL,
                  reason: str = '', resolved_by: str = '系统') -> list[ConflictResolutionLog]:
    """把冲突写入日志；同一活动/类型/对方活动只写一条待裁决记录。"""
    logs = []
    for c in conflicts:
        if c.get('resolved') and result == ConflictResolutionLog.RESULT_PENDING_MANUAL:
            continue
        other_id = c.get('conflict_activity_id')
        if result == ConflictResolutionLog.RESULT_PENDING_MANUAL:
            exists = ConflictResolutionLog.objects.filter(
                activity=activity,
                conflict_type=c['type'],
                conflict_with_activity_id=other_id,
                resolution_result=ConflictResolutionLog.RESULT_PENDING_MANUAL,
            ).exists()
            if exists:
                continue
        log = ConflictResolutionLog.objects.create(
            activity=activity,
            conflict_with_activity_id=other_id,
            conflict_type=c['type'],
            severity=c['severity'],
            resolution_strategy=strategy,
            resolution_result=result,
            reason=reason or c.get('message', ''),
            resolved_by=resolved_by,
        )
        logs.append(log)
    return logs
