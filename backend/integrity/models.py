from django.db import models

from common.models import BaseModel
from activities.models import Activity
from resources.models import Venue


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
