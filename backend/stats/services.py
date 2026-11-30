"""统计口径工具。

场地“使用率”不再用“场地状态=已占用”的占比，而是：
    已占用小时 / 可开放小时
可开放时间按每天 08:00-22:00 计算，活动时间超出部分会裁剪。
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Iterable

from django.utils import timezone

from activities.models import Activity, ActivityEquipment
from resources.models import Equipment, Venue

DAY_START = time(8, 0)
DAY_END = time(22, 0)
DAY_HOURS = 14
ACTIVE_FOR_USAGE = (
    Activity.STATUS_APPROVED,
    Activity.STATUS_IN_PROGRESS,
    Activity.STATUS_ENDED,
)


def default_range(days: int = 30) -> tuple[date, date]:
    """默认覆盖“过去 30 天 + 未来 30 天”，让已排期但尚未发生的活动也纳入统计。"""
    today = timezone.now().date()
    return today - timedelta(days=days), today + timedelta(days=days)


def parse_range(start_raw=None, end_raw=None, days: int = 30) -> tuple[date, date]:
    """解析 ?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD，非法值回退默认范围。"""
    try:
        start = date.fromisoformat(start_raw) if start_raw else None
    except (TypeError, ValueError):
        start = None
    try:
        end = date.fromisoformat(end_raw) if end_raw else None
    except (TypeError, ValueError):
        end = None

    if start is None and end is None:
        return default_range(days)
    if end is None:
        end = timezone.now().date()
    if start is None:
        start = end - timedelta(days=days - 1)
    if start > end:
        start, end = end, start
    return start, end


def _activity_interval(activity: Activity, day: date):
    start = datetime.combine(day, activity.start_time)
    end = datetime.combine(day, activity.end_time)
    day_start = datetime.combine(day, DAY_START)
    day_end = datetime.combine(day, DAY_END)
    start = max(start, day_start)
    end = min(end, day_end)
    return start, end


def _merge_hours(intervals: Iterable[tuple[datetime, datetime]]) -> float:
    intervals = sorted((s, e) for s, e in intervals if e > s)
    if not intervals:
        return 0.0
    total = 0.0
    cur_start, cur_end = intervals[0]
    for start, end in intervals[1:]:
        if start <= cur_end:
            cur_end = max(cur_end, end)
        else:
            total += (cur_end - cur_start).total_seconds() / 3600
            cur_start, cur_end = start, end
    total += (cur_end - cur_start).total_seconds() / 3600
    return total


def venue_utilization(start: date, end: date):
    """返回 (按场地明细, 总体汇总)。"""
    days = (end - start).days + 1
    available_hours = days * DAY_HOURS
    venues = list(Venue.objects.all())
    rows = []
    total_booked = 0.0

    for venue in venues:
        activities = Activity.objects.filter(
            venue=venue, date__range=(start, end), status__in=ACTIVE_FOR_USAGE,
        ).only('id', 'date', 'start_time', 'end_time')
        by_day = {}
        for a in activities:
            by_day.setdefault(a.date, []).append(a)

        booked_hours = 0.0
        for day, items in by_day.items():
            booked_hours += _merge_hours(_activity_interval(a, day) for a in items)

        total_booked += booked_hours
        rate = booked_hours / available_hours * 100 if available_hours else 0
        rows.append({
            'venue_id': venue.id,
            'venue_name': venue.name,
            'venue_type': venue.type,
            'activity_count': activities.count(),
            'booked_hours': round(booked_hours, 1),
            'available_hours': round(available_hours, 1),
            'utilization_rate': round(rate, 2),
            'rate': round(rate, 2),  # 兼容旧前端
        })

    rows.sort(key=lambda x: x['utilization_rate'], reverse=True)
    overall_available = len(venues) * available_hours
    overall_rate = total_booked / overall_available * 100 if overall_available else 0
    summary = {
        'start_date': str(start),
        'end_date': str(end),
        'days': days,
        'venue_count': len(venues),
        'booked_hours': round(total_booked, 1),
        'available_hours': round(overall_available, 1),
        'utilization_rate': round(overall_rate, 2),
    }
    return rows, summary


def equipment_utilization(start: date, end: date):
    """设备当前占用率 + 时间利用率。"""
    days = (end - start).days + 1
    available_unit_hours = days * DAY_HOURS
    rows = []
    equipments = list(Equipment.objects.all())

    for equipment in equipments:
        current_used = max(0, equipment.total_count - equipment.available_count)
        current_rate = current_used / equipment.total_count * 100 if equipment.total_count else 0

        reservations = ActivityEquipment.objects.filter(
            equipment=equipment,
            status__in=[ActivityEquipment.STATUS_PENDING, ActivityEquipment.STATUS_CONFIRMED],
            activity__date__range=(start, end),
            activity__status__in=ACTIVE_FOR_USAGE,
        ).select_related('activity')

        booked_unit_hours = 0.0
        reserved = 0
        confirmed = 0
        for row in reservations:
            duration = (
                datetime.combine(row.activity.date, row.activity.end_time)
                - datetime.combine(row.activity.date, row.activity.start_time)
            ).total_seconds() / 3600
            booked_unit_hours += max(duration, 0) * row.quantity
            if row.status == ActivityEquipment.STATUS_PENDING:
                reserved += row.quantity
            else:
                confirmed += row.quantity

        available_total = equipment.total_count * available_unit_hours
        time_rate = booked_unit_hours / available_total * 100 if available_total else 0

        rows.append({
            'equipment_id': equipment.id,
            'equipment_name': equipment.name,
            'type': equipment.type,
            'used': current_used,
            'total': equipment.total_count,
            'rate': round(current_rate, 1),
            'reserved_count': reserved,
            'confirmed_count': confirmed,
            'time_utilization_rate': round(min(time_rate, 100), 2),
            'available_hours': round(available_unit_hours, 1),
        })

    rows.sort(key=lambda x: x['time_utilization_rate'], reverse=True)
    return rows, {
        'start_date': str(start),
        'end_date': str(end),
        'days': days,
        'equipment_count': len(equipments),
    }
