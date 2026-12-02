from django.test import TestCase
from rest_framework.test import APIClient

from notifications.models import Notification
from users.models import User


class NotificationApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='notify_user', password='pass1234',
            role=User.ROLE_STUDENT, name='通知用户',
        )
        self.other = User.objects.create_user(
            username='notify_other', password='pass1234',
            role=User.ROLE_STUDENT, name='其他用户',
        )
        self.first = Notification.objects.create(
            user=self.user, type=Notification.TYPE_SYSTEM,
            title='第一条', content='内容一',
        )
        self.second = Notification.objects.create(
            user=self.user, type=Notification.TYPE_APPROVAL,
            title='第二条', content='内容二',
        )
        Notification.objects.create(
            user=self.other, type=Notification.TYPE_SYSTEM,
            title='别人的通知', content='不可见',
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_list_detail_and_unread_count(self):
        response = self.client.get('/api/notifications/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['count'], 2)
        self.assertEqual(
            self.client.get(f'/api/notifications/{self.first.id}/').status_code, 200)
        response = self.client.get('/api/notifications/', {'type': 'APPROVAL'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['count'], 1)
        response = self.client.get('/api/notifications/unread_count/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['unread_count'], 2)

    def test_mark_read_and_mark_all_read(self):
        response = self.client.post(f'/api/notifications/{self.first.id}/mark_read/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['data']['is_read'])
        response = self.client.get('/api/notifications/unread_count/')
        self.assertEqual(response.json()['data']['unread_count'], 1)

        response = self.client.post('/api/notifications/mark_all_read/')
        self.assertEqual(response.status_code, 200)
        response = self.client.get('/api/notifications/unread_count/')
        self.assertEqual(response.json()['data']['unread_count'], 0)
