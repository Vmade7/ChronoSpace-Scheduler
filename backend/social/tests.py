from django.test import TestCase
from rest_framework.test import APIClient

from activities.models import Activity
from resources.models import Venue
from social.models import Comment
from users.models import User


class CommentPermissionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='comment_owner', password='pass1234', name='作者')
        self.other = User.objects.create_user(username='comment_other', password='pass1234', name='路人')
        self.venue = Venue.objects.create(name='评论场地', code='CV001', capacity=50)
        self.activity = Activity.objects.create(
            name='公开活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date='2026-12-10', start_time='09:00', end_time='10:00',
            attendees=10, organizer=self.owner, status=Activity.STATUS_APPROVED,
        )
        self.comment = Comment.objects.create(activity=self.activity, user=self.owner, content='原评论')
        self.client = APIClient()
        self.client.force_authenticate(self.other)

    def test_cannot_delete_other_users_comment(self):
        response = self.client.delete(f'/api/comments/{self.comment.id}/')
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Comment.objects.filter(id=self.comment.id).exists())
