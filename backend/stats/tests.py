from datetime import date, time, timedelta

from django.test import TestCase
from rest_framework.test import APIClient

from activities.models import Activity, ConflictResolutionLog
from resources.models import Equipment, Venue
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


class StatsApiCoverageTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='stats_admin', password='pass1234', role=User.ROLE_ADMIN,
            name='统计管理员', department='计算机学院',
        )
        self.venue = Venue.objects.create(name='统计场地', code='STAT-V1', capacity=60)
        self.equipment = Equipment.objects.create(
            name='统计设备', code='STAT-E1', type=Equipment.TYPE_PROJECTOR,
            total_count=5, available_count=3,
        )
        self.activity = Activity.objects.create(
            name='统计覆盖活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date.today(), start_time=time(8, 0), end_time=time(10, 0),
            attendees=20, organizer=self.admin, status=Activity.STATUS_APPROVED,
            credit_hours=2,
        )
        ConflictResolutionLog.objects.create(
            activity=self.activity, conflict_type='VENUE_OVERLAP', severity='WARNING',
            resolution_result=ConflictResolutionLog.RESULT_PENDING_MANUAL,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def test_dashboard_and_my_summary(self):
        response = self.client.get('/api/stats/dashboard/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('approved_count', response.json()['data'])
        self.assertEqual(self.client.get('/api/stats/my-summary/').status_code, 200)

    def test_usage_and_governance_endpoints(self):
        for url in [
            '/api/stats/venue-usage/', '/api/stats/venue-usage/summary/',
            '/api/stats/equipment-usage/', '/api/stats/peak-hours/',
            '/api/stats/dept-summary/', '/api/stats/governance/',
        ]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)

    def test_excel_exports(self):
        for url, filename in [
            ('/api/export/activities/', 'activities.xlsx'),
            ('/api/export/conflicts/', 'conflicts.xlsx'),
        ]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assertIn('spreadsheetml', response['Content-Type'])
            self.assertIn(filename, response['Content-Disposition'])

    def test_admin_stats_forbidden_for_normal_user(self):
        user = User.objects.create_user(
            username='stats_normal', password='pass1234',
            role=User.ROLE_STUDENT, name='普通统计用户',
        )
        client = APIClient()
        client.force_authenticate(user)
        for url in ['/api/stats/venue-usage/', '/api/stats/governance/', '/api/export/activities/']:
            self.assertEqual(client.get(url).status_code, 403, url)
