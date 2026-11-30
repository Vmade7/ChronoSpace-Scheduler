from datetime import date, time

from django.test import TestCase
from rest_framework.test import APIClient

from activities.models import Activity, ActivityRegistration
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
        ActivityRegistration.objects.create(
            activity=self.activity, user=self.other,
            status=ActivityRegistration.STATUS_REGISTERED,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.other)

    def test_user_cannot_check_in_for_someone_else(self):
        response = self.client.post('/api/checkin/', {
            'activity_id': self.activity.id, 'user_id': self.owner.id, 'status': 'on-time',
        }, format='json')
        self.assertEqual(response.status_code, 403)

    def test_user_can_check_in_for_self(self):
        response = self.client.post('/api/checkin/', {
            'activity_id': self.activity.id, 'status': 'on-time',
        }, format='json')
        self.assertEqual(response.status_code, 201)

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
