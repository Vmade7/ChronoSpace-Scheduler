from datetime import date, time, timedelta

from django.test import TestCase
from rest_framework.test import APIClient

from activities.models import Activity
from resources.models import Venue
from users.models import OrganizerGrant, User


class RecommendExplanationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='rec_user', password='pass1234', name='用户')
        # 智能推荐仅对管理员/已授权组织者开放，测试用户授予组织权限
        OrganizerGrant.objects.create(user=self.user, status=OrganizerGrant.STATUS_APPROVED)
        self.venue = Venue.objects.create(
            name='推荐教室', code='RV001', type=Venue.TYPE_CLASSROOM,
            capacity=80, has_projector=True, has_sound=True, has_ac=True, has_microphone=True,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_recommendation_returns_explanation_fields(self):
        response = self.client.get('/api/recommend/', {
            'date': str(date.today() + timedelta(days=1)),
            'duration': 2,
            'attendees': 40,
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()['data']
        self.assertIn('results', data)
        self.assertIn('excluded', data)
        self.assertIn('weights', data)
        if data['results']:
            item = data['results'][0]
            self.assertIn('factor_contributions', item)
            self.assertIn('counterfactuals', item)
            self.assertEqual(len(item['factor_contributions']), 4)

    def test_recommendation_forbidden_for_non_organizer(self):
        plain = User.objects.create_user(username='rec_plain', password='pass1234', name='普通用户')
        client = APIClient()
        client.force_authenticate(plain)
        response = client.get('/api/recommend/', {
            'date': str(date.today() + timedelta(days=1)),
            'duration': 2,
            'attendees': 40,
        })
        self.assertEqual(response.status_code, 403)
