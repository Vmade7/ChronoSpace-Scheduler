from django.db import models

from common.models import BaseModel
from activities.models import Activity
from resources.models import Venue


class OrgIntegrityRecord(BaseModel):
    """组织者诚信记录表（1:1 对应原 Java org_integrity_records）。"""
    organizer = models.OneToOneField('users.User', on_delete=models.CASCADE, related_name='integrity_record')
    total_bookings = models.IntegerField('总预约次数', default=0)
    total_no_shows = models.IntegerField('爽约次数', default=0)
    total_cancellations = models.IntegerField('取消次数', default=0)
    cancel_rate = models.DecimalField('取消率', max_digits=5, decimal_places=4, default=0)
    on_time_confirm_rate = models.DecimalField('按时确认率', max_digits=5, decimal_places=4, default=0)
    integrity_score = models.IntegerField('诚信分', default=100)
    rank = models.IntegerField('诚信分排名', null=True, blank=True)
    is_blacklisted = models.BooleanField('是否黑名单', default=False)
    max_booking_limit = models.IntegerField('同时预约上限', default=5)
    last_calculated_at = models.DateTimeField('最后计算时间', null=True, blank=True)

    class Meta:
        db_table = 'org_integrity_records'
        verbose_name = '组织者诚信记录'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.organizer.username}: {self.integrity_score}分'


class VenueUsageLog(BaseModel):
    """场地使用确认记录表。"""
    STATUS_PENDING = 'PENDING'
    STATUS_CONFIRMED = 'CONFIRMED'
    STATUS_NO_SHOW = 'NO_SHOW'
    STATUS_CHOICES = (
        (STATUS_PENDING, '待确认'),
        (STATUS_CONFIRMED, '已确认'),
        (STATUS_NO_SHOW, '爽约'),
    )

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='usage_logs')
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE, related_name='usage_logs')
    organizer = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='usage_logs')
    confirmed_at = models.DateTimeField('确认时间', null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    no_show_reason = models.TextField('爽约原因', blank=True, default='')
    actual_start_time = models.DateTimeField('实际开始时间', null=True, blank=True)
    actual_end_time = models.DateTimeField('实际结束时间', null=True, blank=True)

    class Meta:
        db_table = 'venue_usage_logs'
        verbose_name = '场地使用确认记录'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.activity.name} - {self.status}'


class CheckInRecord(BaseModel):
    """签到记录表。"""
    STATUS_ON_TIME = 'on-time'
    STATUS_LATE = 'late'
    STATUS_ABSENT = 'absent'
    STATUS_CHOICES = (
        (STATUS_ON_TIME, '正常'),
        (STATUS_LATE, '迟到'),
        (STATUS_ABSENT, '缺勤'),
    )

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='checkin_records')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='checkin_records')
    check_in_time = models.DateTimeField('签到时间', auto_now_add=True)
    status = models.CharField('签到状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_ON_TIME)

    class Meta:
        db_table = 'check_in_records'
        verbose_name = '签到记录'
        verbose_name_plural = verbose_name
        constraints = [
            models.UniqueConstraint(fields=['activity', 'user'], name='unique_checkin'),
        ]

    def __str__(self):
        return f'{self.user.username} @ {self.activity.name}'
