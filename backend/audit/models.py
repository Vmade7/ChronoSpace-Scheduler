from django.db import models

from common.models import BaseModel


class AuditLog(BaseModel):
    """审计日志表：不可删除的操作追溯链（记录前后数据快照）。"""
    OPERATION_CREATE = 'CREATE'
    OPERATION_UPDATE = 'UPDATE'
    OPERATION_DELETE = 'DELETE'
    OPERATION_APPROVE = 'APPROVE'
    OPERATION_REJECT = 'REJECT'
    OPERATION_CANCEL = 'CANCEL'
    OPERATION_CHECKIN = 'CHECKIN'
    OPERATION_OVERRIDE = 'OVERRIDE'
    OPERATION_RESOLVE = 'RESOLVE'
    OPERATION_CHOICES = (
        (OPERATION_CREATE, '新增'),
        (OPERATION_UPDATE, '修改'),
        (OPERATION_DELETE, '删除'),
        (OPERATION_APPROVE, '审批通过'),
        (OPERATION_REJECT, '审批驳回'),
        (OPERATION_CANCEL, '取消'),
        (OPERATION_CHECKIN, '签到'),
        (OPERATION_OVERRIDE, '强制通过'),
        (OPERATION_RESOLVE, '冲突裁决'),
    )

    TARGET_ACTIVITY = 'ACTIVITY'
    TARGET_VENUE = 'VENUE'
    TARGET_EQUIPMENT = 'EQUIPMENT'
    TARGET_USER = 'USER'
    TARGET_CHOICES = (
        (TARGET_ACTIVITY, '活动'),
        (TARGET_VENUE, '场地'),
        (TARGET_EQUIPMENT, '设备'),
        (TARGET_USER, '用户'),
    )

    operator = models.CharField('操作人', max_length=50)
    operation = models.CharField('操作类型', max_length=50, choices=OPERATION_CHOICES)
    target_type = models.CharField('目标类型', max_length=50, choices=TARGET_CHOICES, blank=True, default='')
    target_id = models.IntegerField('目标ID', null=True, blank=True)
    before_snapshot = models.JSONField('操作前快照', null=True, blank=True)
    after_snapshot = models.JSONField('操作后快照', null=True, blank=True)
    ip_address = models.CharField('操作IP', max_length=50, blank=True, default='')

    class Meta:
        db_table = 'audit_logs'
        verbose_name = '审计日志'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['operator']),
            models.Index(fields=['operation']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'{self.operator} {self.operation} {self.target_type}#{self.target_id}'
