"""审计日志写入工具。"""
from audit.models import AuditLog


def log(operator, operation, target_type=None, target_id=None,
        before=None, after=None, request=None):
    ip = ''
    if request is not None:
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR', '')

    AuditLog.objects.create(
        operator=operator,
        operation=operation,
        target_type=target_type or '',
        target_id=target_id,
        before_snapshot=before,
        after_snapshot=after,
        ip_address=ip,
    )
