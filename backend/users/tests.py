from datetime import date, time

from django.test import TestCase
from rest_framework.test import APIClient

from activities.models import Activity, ActivityRegistration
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
            'password2': 'pass1234', 'phone': '13900000000',
        }, format='json')
        self.assertEqual(response.status_code, 400)  # 不在台账

        PersonLedger.objects.create(
            identifier='S200', name='新同学', person_type=PersonLedger.PERSON_STUDENT,
        )
        response = APIClient().post('/api/users/register/', {
            'username': 'S200', 'name': '新同学', 'password': 'pass1234',
            'password2': 'pass1234', 'phone': '13900000000',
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

    def test_capacity_and_cancel_registration(self):
        admin_client = APIClient()
        admin_client.force_authenticate(self.admin)
        activity = Activity.objects.create(
            name='限额活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date(2026, 12, 20), start_time=time(14, 0), end_time=time(16, 0),
            attendees=1, organizer=self.admin, status=Activity.STATUS_APPROVED,
        )
        first = APIClient()
        first.force_authenticate(self.student)
        response = first.post(f'/api/activities/{activity.id}/register/')
        self.assertEqual(response.status_code, 201)

        second = APIClient()
        second.force_authenticate(self.teacher)
        response = second.post(f'/api/activities/{activity.id}/register/')
        self.assertEqual(response.status_code, 400)
        self.assertIn('已满', response.json()['message'])

        response = first.post(f'/api/activities/{activity.id}/cancel-registration/')
        self.assertEqual(response.status_code, 200)
        response = second.post(f'/api/activities/{activity.id}/register/')
        self.assertEqual(response.status_code, 201)

    def test_check_in_requires_registration(self):
        activity = Activity.objects.create(
            name='签到活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date(2026, 12, 20), start_time=time(14, 0), end_time=time(16, 0),
            attendees=10, organizer=self.admin, status=Activity.STATUS_APPROVED,
        )
        student_client = APIClient()
        student_client.force_authenticate(self.student)
        response = student_client.post('/api/checkin/', {
            'activity_id': activity.id, 'status': 'on-time',
        }, format='json')
        self.assertEqual(response.status_code, 400)

        ActivityRegistration.objects.create(
            activity=activity, user=self.student,
            status=ActivityRegistration.STATUS_REGISTERED,
        )
        response = student_client.post('/api/checkin/', {
            'activity_id': activity.id, 'status': 'on-time',
        }, format='json')
        self.assertEqual(response.status_code, 201)
