import re

from django.core import mail
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from activities.models import Activity
from resources.models import Venue
from users.models import OrganizerGrant, PersonLedger, User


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
