from django.test import TestCase
from rest_framework.test import APIClient

from audit.models import AuditLog
from users.models import User


class AuditApiTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='audit_admin', password='pass1234',
            role=User.ROLE_ADMIN, name='审计管理员',
        )
        self.user = User.objects.create_user(
            username='audit_user', password='pass1234',
            role=User.ROLE_STUDENT, name='审计普通用户',
        )
        self.log = AuditLog.objects.create(
            operator='audit_admin', operation=AuditLog.OPERATION_UPDATE,
            target_type=AuditLog.TARGET_ACTIVITY, target_id=1,
            after_snapshot={'name': '测试'},
        )
        self.admin_client = APIClient()
        self.admin_client.force_authenticate(self.admin)
        self.user_client = APIClient()
        self.user_client.force_authenticate(self.user)

    def test_audit_list_and_detail_admin_only(self):
        self.assertEqual(self.admin_client.get('/api/audit/').status_code, 200)
        self.assertEqual(
            self.admin_client.get(f'/api/audit/{self.log.id}/').status_code, 200)
        self.assertEqual(self.user_client.get('/api/audit/').status_code, 403)
