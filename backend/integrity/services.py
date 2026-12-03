"""使用确认服务：审批通过时建立待确认记录，保证使用确认页有可操作数据。"""
from integrity.models import VenueUsageLog


def ensure_usage_log(activity):
    if not activity.venue_id:
        return None
    log, _ = VenueUsageLog.objects.get_or_create(
        activity=activity,
        defaults={
            'venue': activity.venue,
            'organizer': activity.organizer,
            'status': VenueUsageLog.STATUS_PENDING,
        },
    )
    return log
