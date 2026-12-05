"""活动报名领域服务：容量、截止、去重、候补递补、个人日程冲突。"""
from datetime import datetime

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from activities.models import Activity, ActivityRegistration
from notifications.models import notify


class RegistrationError(Exception):
    def __init__(self, message, code='REGISTRATION_ERROR', http_status=400, conflicts=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.http_status = http_status
        self.conflicts = conflicts or []


def registration_limit(activity):
    """0 表示使用预计人数；两者都为 0 时不限制。"""
    return activity.registration_limit or activity.attendees or 0


def registration_deadline(activity):
    if activity.registration_deadline:
        return activity.registration_deadline
    # 未显式设置时，默认活动开始前截止
    return datetime.combine(activity.date, activity.start_time)


def registration_is_open(activity):
    now = timezone.now()
    if not activity.registration_enabled:
        return False
    if activity.status not in (Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS):
        return False
    if now >= registration_deadline(activity):
        return False
    return True


def occupied_count(activity):
    return activity.registrations.filter(status__in=ActivityRegistration.OCCUPIED_STATUSES).count()


def personal_conflicts(user, activity, exclude_registration_id=None):
    """同一登录用户已报名/已通过的活动与当前活动时间重叠。"""
    if not user or not getattr(user, 'is_authenticated', False):
        return []
    qs = ActivityRegistration.objects.filter(
        user=user,
        status__in=ActivityRegistration.OCCUPIED_STATUSES,
        activity__date=activity.date,
        activity__start_time__lt=activity.end_time,
        activity__end_time__gt=activity.start_time,
    ).exclude(activity=activity).select_related('activity', 'activity__venue')
    if exclude_registration_id:
        qs = qs.exclude(pk=exclude_registration_id)
    return [
        {
            'registration_id': r.id,
            'activity_id': r.activity_id,
            'activity_name': r.activity.name,
            'date': str(r.activity.date),
            'start_time': str(r.activity.start_time)[:5],
            'end_time': str(r.activity.end_time)[:5],
            'venue_name': r.activity.venue.name if r.activity.venue else '',
        }
        for r in qs
    ]


def _notify_user(registration, title, content):
    if registration.user_id:
        notify(registration.user, 'SYSTEM', title, content)


def _promote_waitlist_locked(activity):
    """在已锁活动行的事务中递补最早候补。"""
    if not activity.waitlist_enabled:
        return None
    if registration_limit(activity) and occupied_count(activity) >= registration_limit(activity):
        return None
    candidate = activity.registrations.select_for_update().filter(
        status=ActivityRegistration.STATUS_WAITLIST
    ).order_by('created_at', 'id').first()
    if not candidate:
        return None
    candidate.status = (
        ActivityRegistration.STATUS_APPROVED
        if activity.registration_mode == 'AUTO'
        else ActivityRegistration.STATUS_PENDING
    )
    candidate.save(update_fields=['status', 'updated_at'])
    _notify_user(
        candidate, '候补递补成功',
        f'你候补的活动「{activity.name}」已有名额，当前状态：{candidate.get_status_display()}',
    )
    return candidate


@transaction.atomic
def register(activity, data, user=None, force=False):
    locked = Activity.objects.select_for_update().get(pk=activity.pk)
    if not registration_is_open(locked):
        raise RegistrationError('活动当前未开放报名或报名已截止', 'REGISTRATION_CLOSED', 400)

    identifier = (data.get('identifier') or '').strip()
    name = (data.get('name') or '').strip()
    if not identifier or not name:
        raise RegistrationError('姓名和学号/工号不能为空', 'INVALID_DATA', 400)

    existing = locked.registrations.select_for_update().filter(identifier__iexact=identifier).first()
    if existing and existing.status not in (
        ActivityRegistration.STATUS_CANCELLED, ActivityRegistration.STATUS_REJECTED,
    ):
        raise RegistrationError('该学号/工号已经报名或已在候补中', 'DUPLICATE_REGISTRATION', 409)

    if user and getattr(user, 'is_authenticated', False) and not force:
        conflicts = personal_conflicts(user, locked, exclude_registration_id=existing.pk if existing else None)
        if conflicts:
            raise RegistrationError(
                '你已报名同一时段的其他活动，请确认后再提交',
                'PERSONAL_SCHEDULE_CONFLICT', 409, conflicts,
            )

    limit = registration_limit(locked)
    full = bool(limit) and occupied_count(locked) >= limit

    if existing:
        registration = existing
        registration.name = name
        registration.phone = (data.get('phone') or '').strip()
        registration.email = (data.get('email') or '').strip()
        registration.remark = (data.get('remark') or '').strip()
        registration.user = user if user and getattr(user, 'is_authenticated', False) else registration.user
        registration.checked_in_at = None
        registration.status = ActivityRegistration.STATUS_WAITLIST if full else (
            ActivityRegistration.STATUS_APPROVED
            if locked.registration_mode == 'AUTO' else ActivityRegistration.STATUS_PENDING
        )
        registration.save()
    else:
        registration = ActivityRegistration.objects.create(
            activity=locked,
            user=user if user and getattr(user, 'is_authenticated', False) else None,
            name=name,
            identifier=identifier,
            phone=(data.get('phone') or '').strip(),
            email=(data.get('email') or '').strip(),
            remark=(data.get('remark') or '').strip(),
            status=ActivityRegistration.STATUS_WAITLIST if full else (
                ActivityRegistration.STATUS_APPROVED
                if locked.registration_mode == 'AUTO' else ActivityRegistration.STATUS_PENDING
            ),
        )

    if registration.status == ActivityRegistration.STATUS_WAITLIST:
        _notify_user(registration, '已进入候补', f'活动「{locked.name}」已满，你已进入候补队列')
    else:
        _notify_user(
            registration, '报名已提交',
            f'活动「{locked.name}」报名状态：{registration.get_status_display()}',
        )
    return registration


@transaction.atomic
def cancel(registration):
    locked = ActivityRegistration.objects.select_for_update().select_related('activity').get(pk=registration.pk)
    if locked.status in (ActivityRegistration.STATUS_CANCELLED, ActivityRegistration.STATUS_REJECTED):
        return locked
    was_occupied = locked.status in ActivityRegistration.OCCUPIED_STATUSES
    locked.status = ActivityRegistration.STATUS_CANCELLED
    locked.save(update_fields=['status', 'updated_at'])
    if was_occupied:
        activity = Activity.objects.select_for_update().get(pk=locked.activity_id)
        _promote_waitlist_locked(activity)
    return locked


@transaction.atomic
def approve(registration):
    locked = ActivityRegistration.objects.select_for_update().select_related('activity').get(pk=registration.pk)
    if locked.status not in (ActivityRegistration.STATUS_PENDING, ActivityRegistration.STATUS_WAITLIST):
        raise RegistrationError('当前报名状态不能审核通过', 'INVALID_STATUS', 400)
    activity = Activity.objects.select_for_update().get(pk=locked.activity_id)
    if locked.status == ActivityRegistration.STATUS_WAITLIST:
        if registration_limit(activity) and occupied_count(activity) >= registration_limit(activity):
            raise RegistrationError('活动名额已满，不能通过候补', 'CAPACITY_FULL', 409)
    locked.status = ActivityRegistration.STATUS_APPROVED
    locked.save(update_fields=['status', 'updated_at'])
    _notify_user(locked, '报名审核通过', f'活动「{locked.activity.name}」报名已通过')
    return locked


@transaction.atomic
def reject(registration, reason=''):
    locked = ActivityRegistration.objects.select_for_update().select_related('activity').get(pk=registration.pk)
    was_occupied = locked.status in ActivityRegistration.OCCUPIED_STATUSES
    locked.status = ActivityRegistration.STATUS_REJECTED
    locked.remark = reason or locked.remark
    locked.save(update_fields=['status', 'remark', 'updated_at'])
    if was_occupied:
        activity = Activity.objects.select_for_update().get(pk=locked.activity_id)
        _promote_waitlist_locked(activity)
    _notify_user(locked, '报名未通过', f'活动「{locked.activity.name}」报名未通过')
    return locked


@transaction.atomic
def check_in(registration):
    locked = ActivityRegistration.objects.select_for_update().select_related('activity').get(pk=registration.pk)
    if locked.status not in (ActivityRegistration.STATUS_APPROVED, ActivityRegistration.STATUS_PENDING):
        raise RegistrationError('只有已通过或待审核的报名可以核销', 'INVALID_STATUS', 400)
    locked.status = ActivityRegistration.STATUS_CHECKED_IN
    locked.checked_in_at = timezone.now()
    locked.save(update_fields=['status', 'checked_in_at', 'updated_at'])
    _notify_user(locked, '现场核销成功', f'活动「{locked.activity.name}」已完成核销')
    return locked


def notify_registrants(activity, title, content):
    """活动取消/变更时给所有未取消报名者发通知。"""
    for registration in activity.registrations.exclude(
        status__in=[ActivityRegistration.STATUS_CANCELLED, ActivityRegistration.STATUS_REJECTED]
    ).select_related('user'):
        _notify_user(registration, title, content)
