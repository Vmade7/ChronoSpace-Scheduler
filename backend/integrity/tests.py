from datetime import date, time

from django.test import TestCase
from rest_framework.test import APIClient

from activities.models import Activity
from resources.models import Venue
from users.models import OrganizerGrant
from users.models import User


class IntegrityPermissionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner_t', password='pass1234', name='组织者')
        self.other = User.objects.create_user(username='other_i', password='pass1234', name='其他人')
        self.venue = Venue.objects.create(name='测试场地', code='IV001', capacity=100)
        self.activity = Activity.objects.create(
            name='已通过活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date(2026, 12, 10), start_time=time(9, 0), end_time=time(11, 0),
            attendees=20, organizer=self.owner, status=Activity.STATUS_APPROVED,
        )
        OrganizerGrant.objects.create(
            user=self.owner, status=OrganizerGrant.STATUS_APPROVED,
            granted_by=None, reason='测试授权',
        )
        self.client = APIClient()
        self.client.force_authenticate(self.other)

    def test_user_cannot_confirm_other_activity_usage(self):
        response = self.client.post('/api/usage/confirm/', {
            'activity_id': self.activity.id,
        }, format='json')
        self.assertEqual(response.status_code, 403)

    def test_owner_can_confirm_after_activity_started(self):
        self.activity.status = Activity.STATUS_ENDED
        self.activity.save(update_fields=['status'])
        owner_client = APIClient()
        owner_client.force_authenticate(self.owner)
        response = owner_client.post('/api/usage/confirm/', {
            'activity_id': self.activity.id,
        }, format='json')
        self.assertEqual(response.status_code, 200)


class IntegrityApiCoverageTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='integrity_admin', password='pass1234',
            role=User.ROLE_ADMIN, name='诚信管理员',
        )
        self.owner = User.objects.create_user(
            username='integrity_owner', password='pass1234',
            role=User.ROLE_STUDENT, name='诚信组织者',
        )
        OrganizerGrant.objects.create(
            user=self.owner, status=OrganizerGrant.STATUS_APPROVED,
            granted_by=self.admin, reason='测试',
        )
        self.venue = Venue.objects.create(name='诚信场地', code='INT-V1', capacity=50)
        self.activity = Activity.objects.create(
            name='诚信活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date(2027, 3, 1), start_time=time(9, 0), end_time=time(11, 0),
            attendees=10, organizer=self.owner, status=Activity.STATUS_APPROVED,
        )
        self.owner_client = APIClient()
        self.owner_client.force_authenticate(self.owner)
        self.admin_client = APIClient()
        self.admin_client.force_authenticate(self.admin)

    def test_confirm_usage_sets_activity_in_progress(self):
        response = self.owner_client.post('/api/usage/confirm/', {
            'activity_id': self.activity.id,
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.activity.refresh_from_db()
        self.assertEqual(self.activity.status, Activity.STATUS_IN_PROGRESS)

    def test_usage_confirm_no_show_and_logs(self):
        response = self.owner_client.post('/api/usage/confirm/', {
            'activity_id': self.activity.id,
        }, format='json')
        self.assertEqual(response.status_code, 200)
        response = self.owner_client.get('/api/usage-logs/')
        self.assertEqual(response.status_code, 200)
        log_id = response.json()['data']['results'][0]['id']
        response = self.owner_client.get('/api/usage-logs/', {'search': '诚信活动'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['count'], 1)
        self.assertEqual(self.owner_client.get(f'/api/usage-logs/{log_id}/').status_code, 200)

        self.activity.status = Activity.STATUS_APPROVED
        self.activity.save(update_fields=['status'])
        response = self.admin_client.post('/api/usage/no-show/', {
            'activity_id': self.activity.id, 'no_show_reason': '未到场',
        }, format='json')
        self.assertEqual(response.status_code, 200)
