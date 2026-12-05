import secrets

from django.db import models

from common.models import BaseModel
from resources.models import Venue, Equipment


class Activity(BaseModel):
    """活动表：含状态机（与原 Java 系统 activities 表 1:1 对应）。"""
    TYPE_LECTURE = 'LECTURE'
    TYPE_CLUB = 'CLUB'
    TYPE_SPORTS = 'SPORTS'
    TYPE_ART = 'ART'
    TYPE_MEETING = 'MEETING'
    TYPE_OTHER = 'OTHER'
    TYPE_CHOICES = (
        (TYPE_LECTURE, '学术讲座'),
        (TYPE_CLUB, '社团活动'),
        (TYPE_SPORTS, '体育赛事'),
        (TYPE_ART, '文艺汇演'),
        (TYPE_MEETING, '会议'),
        (TYPE_OTHER, '其他'),
    )

    STATUS_DRAFT = 'DRAFT'
    STATUS_PENDING = 'PENDING'
    STATUS_APPROVED = 'APPROVED'
    STATUS_REJECTED = 'REJECTED'
    STATUS_IN_PROGRESS = 'IN_PROGRESS'
    STATUS_ENDED = 'ENDED'
    STATUS_CANCELLED = 'CANCELLED'
    STATUS_WITHDRAWN = 'WITHDRAWN'
    STATUS_CHOICES = (
        (STATUS_DRAFT, '草稿'),
        (STATUS_PENDING, '待审批'),
        (STATUS_APPROVED, '已通过'),
        (STATUS_REJECTED, '已驳回'),
        (STATUS_IN_PROGRESS, '进行中'),
        (STATUS_ENDED, '已结束'),
        (STATUS_CANCELLED, '已取消'),
        (STATUS_WITHDRAWN, '已撤回'),
    )

    name = models.CharField('活动名称', max_length=200)
    type = models.CharField('活动类型', max_length=50, choices=TYPE_CHOICES, default=TYPE_OTHER)
    venue = models.ForeignKey(Venue, verbose_name='场地', on_delete=models.SET_NULL,
                              null=True, blank=True, related_name='activities')
    date = models.DateField('活动日期')
    start_time = models.TimeField('开始时间')
    end_time = models.TimeField('结束时间')
    attendees = models.IntegerField('预计人数', default=0)
    organizer = models.ForeignKey('users.User', verbose_name='组织者', on_delete=models.CASCADE,
                                  related_name='organized_activities')
    contact_name = models.CharField('联系人姓名', max_length=50, blank=True, default='')
    contact_phone = models.CharField('联系人电话', max_length=20, blank=True, default='')
    description = models.TextField('活动描述（Markdown）', blank=True, default='')
    cover = models.CharField('活动封面图', max_length=500, null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    state_updated_at = models.DateTimeField('状态更新时间', null=True, blank=True)
    credit_hours = models.DecimalField('学分时长（小时）', max_digits=3, decimal_places=1, default=0)
    approval_remark = models.TextField('审批备注', blank=True, default='')
    is_locked = models.BooleanField('是否锁定', default=False)
    locked_reason = models.TextField('锁定原因', blank=True, default='')

    # 报名配置：活动审批通过后，组织者可分享报名二维码
    share_code = models.CharField('报名分享码', max_length=24, unique=True, null=True, blank=True)
    registration_enabled = models.BooleanField('是否开启报名', default=True)
    registration_deadline = models.DateTimeField('报名截止时间', null=True, blank=True)
    registration_limit = models.PositiveIntegerField('报名人数上限', default=0, help_text='0 表示使用预计人数')
    registration_mode = models.CharField(
        '报名审核方式', max_length=10,
        choices=(('AUTO', '自动通过'), ('MANUAL', '人工审核')), default='AUTO',
    )
    waitlist_enabled = models.BooleanField('是否开启候补', default=True)

    class Meta:
        db_table = 'activities'
        verbose_name = '活动'
        verbose_name_plural = verbose_name
        ordering = ['-date', 'start_time']

    def save(self, *args, **kwargs):
        if not self.share_code:
            while True:
                code = secrets.token_urlsafe(9).replace('-', '').replace('_', '')[:12]
                if not Activity.objects.filter(share_code=code).exists():
                    self.share_code = code
                    break
        super().save(*args, **kwargs)

    @property
    def registration_limit_effective(self):
        return self.registration_limit or self.attendees or 0

    def __str__(self):
        return self.name


class ActivityRegistration(BaseModel):
    """活动报名记录：公开分享页提交，组织者审核/核销。"""
    STATUS_PENDING = 'PENDING'
    STATUS_APPROVED = 'APPROVED'
    STATUS_REJECTED = 'REJECTED'
    STATUS_WAITLIST = 'WAITLIST'
    STATUS_CANCELLED = 'CANCELLED'
    STATUS_CHECKED_IN = 'CHECKED_IN'
    STATUS_CHOICES = (
        (STATUS_PENDING, '待审核'),
        (STATUS_APPROVED, '已通过'),
        (STATUS_REJECTED, '已拒绝'),
        (STATUS_WAITLIST, '候补中'),
        (STATUS_CANCELLED, '已取消'),
        (STATUS_CHECKED_IN, '已核销'),
    )
    OCCUPIED_STATUSES = (STATUS_PENDING, STATUS_APPROVED, STATUS_CHECKED_IN)

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(
        'users.User', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='activity_registrations', verbose_name='报名账号',
    )
    name = models.CharField('姓名', max_length=50)
    identifier = models.CharField('学号/工号', max_length=50)
    phone = models.CharField('手机号', max_length=20, blank=True, default='')
    email = models.EmailField('邮箱', blank=True, default='')
    remark = models.CharField('备注', max_length=200, blank=True, default='')
    status = models.CharField('报名状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    ticket_code = models.CharField('报名凭证', max_length=32, unique=True)
    checked_in_at = models.DateTimeField('核销时间', null=True, blank=True)

    class Meta:
        db_table = 'activity_registrations'
        verbose_name = '活动报名'
        verbose_name_plural = verbose_name
        ordering = ['created_at']
        constraints = [
            models.UniqueConstraint(fields=['activity', 'identifier'], name='unique_activity_registration_identifier'),
        ]

    def save(self, *args, **kwargs):
        if not self.ticket_code:
            while True:
                code = secrets.token_urlsafe(12).replace('-', '').replace('_', '')[:16]
                if not ActivityRegistration.objects.filter(ticket_code=code).exists():
                    self.ticket_code = code
                    break
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.activity.name} - {self.name}({self.identifier})'


class ActivityEquipment(BaseModel):
    """活动-设备关联表：资源捆绑（PENDING/CONFIRMED/RETURNED）。"""
    STATUS_PENDING = 'PENDING'
    STATUS_CONFIRMED = 'CONFIRMED'
    STATUS_RETURNED = 'RETURNED'
    STATUS_CHOICES = (
        (STATUS_PENDING, '待确认'),
        (STATUS_CONFIRMED, '已出库'),
        (STATUS_RETURNED, '已归还'),
    )

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='activity_equipment')
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='activity_equipment')
    quantity = models.IntegerField('申请数量', default=1)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)

    class Meta:
        db_table = 'activity_equipment'
        verbose_name = '活动-设备关联'
        verbose_name_plural = verbose_name
        constraints = [
            models.UniqueConstraint(fields=['activity', 'equipment'], name='unique_activity_equipment'),
        ]

    def __str__(self):
        return f'{self.activity.name} - {self.equipment.name}'


class ActivityStateHistory(BaseModel):
    """活动状态流转历史表：每次状态变更双写记录。"""
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='state_history')
    from_status = models.CharField('原状态', max_length=20, blank=True, default='')
    to_status = models.CharField('新状态', max_length=20)
    operator = models.CharField('操作人', max_length=50)
    remark = models.TextField('流转备注', blank=True, default='')

    class Meta:
        db_table = 'activity_state_history'
        verbose_name = '状态流转历史'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.activity_id}: {self.from_status} -> {self.to_status}'


class ConflictResolutionLog(BaseModel):
    """冲突解决日志表。"""
    STRATEGY_FIRST_COME = 'FIRST_COME'
    STRATEGY_MANUAL = 'MANUAL_REVIEW'
    STRATEGY_CHOICES = (
        (STRATEGY_FIRST_COME, '先到先得'),
        (STRATEGY_MANUAL, '人工审核'),
    )

    RESULT_ALLOWED = 'ALLOWED'
    RESULT_REJECTED = 'REJECTED'
    RESULT_PENDING_MANUAL = 'PENDING_MANUAL'
    RESULT_CHOICES = (
        (RESULT_ALLOWED, '允许'),
        (RESULT_REJECTED, '拒绝'),
        (RESULT_PENDING_MANUAL, '待人工审核'),
    )

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='conflict_logs_as_activity')
    # 容量/维护/设备类冲突不一定有"另一方活动"，因此允许为空
    conflict_with_activity = models.ForeignKey(
        Activity, on_delete=models.CASCADE, related_name='conflict_logs_as_conflict',
        null=True, blank=True,
    )
    conflict_type = models.CharField('冲突类型', max_length=40, blank=True, default='')
    severity = models.CharField('严重级别', max_length=20, blank=True, default='')
    resolution_strategy = models.CharField('解决策略', max_length=50, choices=STRATEGY_CHOICES, default=STRATEGY_MANUAL)
    resolution_result = models.CharField('解决结果', max_length=20, choices=RESULT_CHOICES, default=RESULT_PENDING_MANUAL)
    reason = models.TextField('原因说明', blank=True, default='')
    resolved_by = models.CharField('解决人', max_length=50, blank=True, default='')

    class Meta:
        db_table = 'conflict_resolution_logs'
        verbose_name = '冲突解决日志'
        verbose_name_plural = verbose_name

    def __str__(self):
        other = self.conflict_with_activity_id or '资源'
        return f'{self.activity_id} vs {other} ({self.conflict_type or "CONFLICT"})'
