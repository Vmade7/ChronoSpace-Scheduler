"""诚信度计算服务（1:1 移植自原 Java 诚信分体系）。

诚信分规则：
- 初始 100 分
- 每次爽约（NO_SHOW）：-15 分
- 每次取消活动（CANCELLED）：-5 分
- 签到迟到：-3 分；缺勤：-5 分
- 低于 60 分进入黑名单，预约上限降为 2
"""
from django.utils import timezone

from activities.models import Activity
from integrity.models import OrgIntegrityRecord, VenueUsageLog, CheckInRecord


def ensure_record(user) -> OrgIntegrityRecord:
    record, _ = OrgIntegrityRecord.objects.get_or_create(organizer=user)
    return record


def recalc_integrity(user) -> OrgIntegrityRecord:
    """根据用户的爽约/取消/签到记录重新计算诚信分。"""
    record = ensure_record(user)

    no_shows = VenueUsageLog.objects.filter(organizer=user, status=VenueUsageLog.STATUS_NO_SHOW).count()
    cancellations = Activity.objects.filter(organizer=user, status=Activity.STATUS_CANCELLED).count()
    late = CheckInRecord.objects.filter(user=user, status=CheckInRecord.STATUS_LATE).count()
    absent = CheckInRecord.objects.filter(user=user, status=CheckInRecord.STATUS_ABSENT).count()
    bookings = Activity.objects.filter(
        organizer=user,
        status__in=[Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS, Activity.STATUS_ENDED],
    ).count()

    total_confirms = VenueUsageLog.objects.filter(organizer=user).count()
    on_time = VenueUsageLog.objects.filter(organizer=user, status=VenueUsageLog.STATUS_CONFIRMED).count()

    record.total_bookings = bookings
    record.total_no_shows = no_shows
    record.total_cancellations = cancellations
    record.cancel_rate = round(cancellations / max(bookings + cancellations, 1), 4)
    record.on_time_confirm_rate = round(on_time / max(total_confirms, 1), 4)

    score = 100 - 15 * no_shows - 5 * cancellations - 3 * late - 5 * absent
    record.integrity_score = max(0, score)
    record.is_blacklisted = record.integrity_score < 60
    record.max_booking_limit = 2 if record.is_blacklisted else 5
    record.last_calculated_at = timezone.now()
    record.save()
    return record


def refresh_rankings():
    """重算诚信分排名（管理员查看排行榜时触发）。"""
    records = list(OrgIntegrityRecord.objects.all().order_by('-integrity_score'))
    for idx, r in enumerate(records, start=1):
        if r.rank != idx:
            r.rank = idx
            r.save(update_fields=['rank', 'updated_at'])
