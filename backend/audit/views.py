from rest_framework import viewsets

from audit.models import AuditLog
from audit.serializers import AuditLogSerializer
from common.permissions import IsAdminUser


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """审计日志查询：/api/audit/（管理员）"""
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminUser]
    filterset_fields = ['operation', 'target_type', 'operator']
    search_fields = ['operator', 'target_type']
    ordering_fields = ['created_at']
