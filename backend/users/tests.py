import os
import re
from unittest.mock import patch

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from activities.models import Activity
from resources.models import Venue
from users.models import OrganizerGrant, PersonLedger, User
from users.services import ensure_admin_account


class RoleAndRegistrationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_role', password='pass1234', role=User.ROLE_ADMIN, name='管理员')
        self.teacher_ledger = PersonLedger.objects.create(
            identifier='T100', name='李老师', person_type=PersonLedger.PERSON_TEACHER,
            department='计算机学院',
        )
        self.student_ledger = PersonLedger.objects.create(
            identifier='S100', name='张同学', person_type=PersonLedger.PERSON_STUDENT,
            department='计算机学院',
        )
        self.teacher = User.objects.create_user(
            username='T100', password='pass1234', role=User.ROLE_TEACHER,
            name='李老师', ledger=self.teacher_ledger,
        )
        self.student = User.objects.create_user(
            username='S100', password='pass1234', role=User.ROLE_STUDENT,
            name='张同学', ledger=self.student_ledger,
        )
        self.venue = Venue.objects.create(name='角色测试场地', code='RV100', capacity=50)
        self.client = APIClient()
        self.client.force_authenticate(self.teacher)

    def _payload(self, name='角色测试活动', attendees=10):
        return {
            'name': name, 'type': 'LECTURE', 'venue': self.venue.id,
            'date': '2026-12-20', 'start_time': '14:00', 'end_time': '16:00',
            'attendees': attendees,
        }

    def test_registration_inherits_role_and_requires_ledger(self):
        response = APIClient().post('/api/users/register/', {
            'username': 'S200', 'name': '新同学', 'password': 'pass1234',
            'password2': 'pass1234', 'phone': '13900000000', 'email': 'S200@czust.edu.cn',
        }, format='json')
        self.assertEqual(response.status_code, 400)  # 不在台账
        self.assertIn('台账', response.json()['message'])

        PersonLedger.objects.create(
            identifier='S200', name='新同学', person_type=PersonLedger.PERSON_STUDENT,
        )
        response = APIClient().post('/api/users/register/', {
            'username': 'S200', 'name': '新同学', 'password': 'pass1234',
            'password2': 'pass1234', 'phone': '13900000000', 'email': 'S200@czust.edu.cn',
        }, format='json')
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username='S200')
        self.assertEqual(user.role, User.ROLE_STUDENT)
        self.assertEqual(user.ledger.identifier, 'S200')

    def test_profile_accepts_uploaded_avatar_url(self):
        url = 'https://minio.mniyang.com/campus-media/media/uploads/images/avatar.png'
        response = self.client.put('/api/users/profile/', {'avatar': url}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['avatar'], url)
        self.teacher.refresh_from_db()
        self.assertEqual(self.teacher.avatar.name, url)

    def test_teacher_cannot_create_without_organizer_grant(self):
        response = self.client.post('/api/activities/', self._payload(), format='json')
        self.assertEqual(response.status_code, 403)

    def test_admin_grant_allows_create_and_revoke_locks_draft(self):
        admin_client = APIClient()
        admin_client.force_authenticate(self.admin)
        response = admin_client.post(
            f'/api/users/manage/{self.student.id}/grant_organizer/',
            {'reason': '测试授权'}, format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.get(id=self.student.id).is_organizer)

        response = self.client.post('/api/activities/', self._payload(), format='json')
        # teacher 仍然未授权；换 student 创建
        self.assertEqual(response.status_code, 403)
        student_client = APIClient()
        student_client.force_authenticate(self.student)
        response = student_client.post('/api/activities/', self._payload(), format='json')
        self.assertEqual(response.status_code, 201)
        activity_id = response.json()['data']['id']

        response = admin_client.post(
            f'/api/users/manage/{self.student.id}/revoke_organizer/',
            {'reason': '测试撤销'}, format='json',
        )
        self.assertEqual(response.status_code, 200)
        activity = Activity.objects.get(id=activity_id)
        self.assertTrue(activity.is_locked)

        response = student_client.patch(
            f'/api/activities/{activity_id}/', {'name': '撤销后改名'}, format='json')
        self.assertIn(response.status_code, (400, 403))
        self.assertEqual(Activity.objects.get(id=activity_id).name, '角色测试活动')


class AuthAndAdminApiTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='api_admin', password='pass1234', role=User.ROLE_ADMIN,
            name='接口管理员', email='api-admin@example.com',
        )
        self.student_ledger = PersonLedger.objects.create(
            identifier='S410', name='接口学生', person_type=PersonLedger.PERSON_STUDENT,
            department='计算机学院',
        )
        self.student = User.objects.create_user(
            username='S410', password='pass1234', role=User.ROLE_STUDENT,
            name='接口学生', ledger=self.student_ledger, email='s410@example.com',
        )
        self.admin_client = APIClient()
        self.admin_client.force_authenticate(self.admin)
        self.student_client = APIClient()
        self.student_client.force_authenticate(self.student)

    def test_login_refresh_logout_and_profile(self):
        client = APIClient()
        response = client.post('/api/users/login/', {
            'username': 'S410', 'password': 'pass1234',
        }, format='json')
        self.assertEqual(response.status_code, 200)
        tokens = response.json()['data']
        self.assertIn('access', tokens)
        self.assertIn('refresh', tokens)

        response = client.post('/api/users/token/refresh/', {
            'refresh': tokens['refresh'],
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.json()['data'])

        client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = client.post('/api/users/logout/', {}, format='json')
        self.assertEqual(response.status_code, 200)

        response = self.student_client.get('/api/users/profile/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['username'], 'S410')
        response = self.student_client.put('/api/users/profile/', {
            'name': '接口学生改名', 'phone': '13900000111',
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['name'], '接口学生改名')

    def test_change_password(self):
        response = self.student_client.post('/api/users/change-password/', {
            'old_password': 'pass1234', 'new_password': 'newpass123',
        }, format='json')
        self.assertEqual(response.status_code, 200)
        response = APIClient().post('/api/users/login/', {
            'username': 'S410', 'password': 'newpass123',
        }, format='json')
        self.assertEqual(response.status_code, 200)

    def test_admin_user_management_and_actions(self):
        response = self.admin_client.get('/api/users/manage/')
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.json()['data']['count'], 1)
        response = self.admin_client.get(f'/api/users/manage/{self.student.id}/')
        self.assertEqual(response.status_code, 200)
        response = self.admin_client.patch(
            f'/api/users/manage/{self.student.id}/', {'name': '管理员改名'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['name'], '管理员改名')

        response = self.admin_client.post('/api/users/manage/', {
            'username': 'new', 'name': 'new',
        }, format='json')
        self.assertEqual(response.status_code, 405)
        response = self.admin_client.delete(f'/api/users/manage/{self.student.id}/')
        self.assertEqual(response.status_code, 405)
        response = self.admin_client.post(
            f'/api/users/manage/{self.student.id}/assign_role/', {'role': 'ADMIN'}, format='json')
        self.assertEqual(response.status_code, 400)
        response = self.admin_client.post(
            f'/api/users/manage/{self.student.id}/reset_password/',
            {'new_password': 'reset1234'}, format='json')
        self.assertEqual(response.status_code, 200)
        response = APIClient().post('/api/users/login/', {
            'username': 'S410', 'password': 'reset1234',
        }, format='json')
        self.assertEqual(response.status_code, 200)

    def test_grant_and_revoke_organizer(self):
        response = self.admin_client.post(
            f'/api/users/manage/{self.student.id}/grant_organizer/',
            {'reason': '接口测试'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['data']['is_organizer'])
        response = self.admin_client.post(
            f'/api/users/manage/{self.student.id}/revoke_organizer/',
            {'reason': '接口测试撤销'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['data']['user']['is_organizer'])

    def test_ledger_list_detail_and_import(self):
        response = self.admin_client.get('/api/users/ledger/')
        self.assertEqual(response.status_code, 200)
        response = self.admin_client.get(f'/api/users/ledger/{self.student_ledger.id}/')
        self.assertEqual(response.status_code, 200)

        csv_file = SimpleUploadedFile(
            'ledger.csv',
            'identifier,name,person_type,department\nS411,导入学生,STUDENT,计算机学院\n'.encode('utf-8'),
            content_type='text/csv',
        )
        response = self.admin_client.post(
            '/api/users/ledger/import/', {'file': csv_file}, format='multipart')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(PersonLedger.objects.filter(identifier='S411').exists())

    def test_ledger_xlsx_with_title_row(self):
        wb = Workbook()
        ws = wb.active
        ws.append(['人员台账模板'])
        ws.append(['identifier', 'name', 'person_type', 'department'])
        ws.append(['24039999', '测试导入', 'STUDENT', '计算机学院'])
        from io import BytesIO
        buffer = BytesIO()
        wb.save(buffer)
        uploaded = SimpleUploadedFile(
            '小组账号.xlsx', buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response = self.admin_client.post(
            '/api/users/ledger/import/', {'file': uploaded}, format='multipart')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['created'], 1)
        self.assertTrue(PersonLedger.objects.filter(identifier='24039999', name='测试导入').exists())

    def test_resend_verification_is_generic(self):
        unverified = User.objects.create_user(
            username='unverified', password='pass1234', role=User.ROLE_STUDENT,
            name='未验证', email='unverified@example.com', is_email_verified=False,
        )
        response = APIClient().post('/api/users/resend-verification/', {
            'email': unverified.email,
        }, format='json')
        self.assertEqual(response.status_code, 200)
        response = APIClient().post('/api/users/resend-verification/', {
            'email': 'nobody@example.com',
        }, format='json')
        self.assertEqual(response.status_code, 200)


class AdminEnvSyncTests(TestCase):
    @patch.dict(os.environ, {
        'ADMIN_USERNAME': 'compose_admin',
        'ADMIN_PASSWORD': 'first-pass',
        'ADMIN_EMAIL': 'compose@example.com',
        'ADMIN_NAME': '部署管理员',
    }, clear=False)
    def test_admin_credentials_follow_environment(self):
        user, created = ensure_admin_account()
        self.assertTrue(created)
        self.assertEqual(user.username, 'compose_admin')
        self.assertTrue(user.check_password('first-pass'))
        self.assertEqual(user.role, User.ROLE_ADMIN)

        with patch.dict(os.environ, {'ADMIN_PASSWORD': 'second-pass'}, clear=False):
            user, created = ensure_admin_account()
        self.assertFalse(created)
        user.refresh_from_db()
        self.assertTrue(user.check_password('second-pass'))
        self.assertFalse(user.check_password('first-pass'))
