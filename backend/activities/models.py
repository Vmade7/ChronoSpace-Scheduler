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
    cover = models.ImageField('活动封面图', upload_to='activities/', null=True, blank=True)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    state_updated_at = models.DateTimeField('状态更新时间', null=True, blank=True)
    credit_hours = models.DecimalField('学分时长（小时）', max_digits=3, decimal_places=1, default=0)
    priority = models.IntegerField('优先级', default=0)
    approval_remark = models.TextField('审批备注', blank=True, default='')
    registration_required = models.BooleanField('是否需要报名', default=True)
    registration_deadline = models.DateTimeField('报名截止时间', null=True, blank=True)
    is_locked = models.BooleanField('是否锁定', default=False)
    locked_reason = models.TextField('锁定原因', blank=True, default='')

    class Meta:
        db_table = 'activities'
        verbose_name = '活动'
        verbose_name_plural = verbose_name
        ordering = ['-date', 'start_time']

    def __str__(self):
        return self.name


class ActivityRegistration(BaseModel):
    """活动报名：学生/教师对已通过活动报名或取消报名。"""
    STATUS_REGISTERED = 'REGISTERED'
    STATUS_CANCELLED = 'CANCELLED'
    STATUS_CHOICES = (
        (STATUS_REGISTERED, '已报名'),
        (STATUS_CANCELLED, '已取消'),
    )

    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='activity_registrations')
    status = models.CharField('报名状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_REGISTERED)
    cancelled_at = models.DateTimeField('取消时间', null=True, blank=True)

    class Meta:
        db_table = 'activity_registrations'
        verbose_name = '活动报名'
        verbose_name_plural = verbose_name
        constraints = [
            models.UniqueConstraint(fields=['activity', 'user'], name='unique_activity_registration'),
        ]
        indexes = [
            models.Index(fields=['activity', 'status']),
            models.Index(fields=['user', 'status']),
        ]

    def __str__(self):
        return f'{self.user.username} -> {self.activity.name} ({self.status})'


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
    STRATEGY_PRIORITY = 'PRIORITY'
    STRATEGY_FIRST_COME = 'FIRST_COME'
    STRATEGY_MANUAL = 'MANUAL_REVIEW'
    STRATEGY_CHOICES = (
        (STRATEGY_PRIORITY, '优先级裁决'),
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
