from datetime import date, time, timedelta

from django.test import TestCase
from rest_framework.test import APIClient

from activities.models import Activity
from resources.models import Venue
from users.models import User


class VenueUtilizationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='stats_user', password='pass1234', name='用户', role=User.ROLE_ADMIN)
        self.venue = Venue.objects.create(name='统计教室', code='SV001', capacity=50)
        self.today = date.today()
        Activity.objects.create(
            name='统计活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=self.today, start_time=time(8, 0), end_time=time(12, 0),
            attendees=20, organizer=self.user, status=Activity.STATUS_APPROVED,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_venue_usage_is_time_based(self):
        response = self.client.get('/api/stats/venue-usage/', {
            'start_date': str(self.today), 'end_date': str(self.today),
        })
        self.assertEqual(response.status_code, 200)
        row = response.json()['data'][0]
        self.assertEqual(row['booked_hours'], 4.0)
        self.assertEqual(row['available_hours'], 14.0)
        self.assertAlmostEqual(row['utilization_rate'], 28.57, places=1)
        self.assertEqual(row['activity_count'], 1)
