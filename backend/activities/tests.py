from datetime import date, time

from django.test import TestCase
from rest_framework.test import APIClient

from activities.models import Activity, ActivityEquipment, ConflictResolutionLog
from users.models import OrganizerGrant
from resources.models import Equipment, Venue
from users.models import User


class ActivityConflictTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_t', password='pass1234', role=User.ROLE_ADMIN, name='管理员')
        self.user = User.objects.create_user(
            username='user_t', password='pass1234', role=User.ROLE_USER, name='学生')
        self.other = User.objects.create_user(
            username='other_t', password='pass1234', role=User.ROLE_USER, name='另一个')
        self.venue = Venue.objects.create(
            name='测试教室', code='T001', type=Venue.TYPE_CLASSROOM,
            capacity=60, status=Venue.STATUS_AVAILABLE,
        )
        self.equipment = Equipment.objects.create(
            name='测试投影仪', code='TE001', type=Equipment.TYPE_PROJECTOR,
            total_count=8, available_count=8, status=Equipment.STATUS_AVAILABLE,
        )
        OrganizerGrant.objects.create(
            user=self.user, status=OrganizerGrant.STATUS_APPROVED,
            granted_by=self.admin, reason='测试授权',
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _activity(self, name='活动', start=time(14, 0), end=time(16, 0), **kwargs):
        return Activity.objects.create(
            name=name, type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date(2026, 12, 10), start_time=start, end_time=end,
            attendees=kwargs.pop('attendees', 30), organizer=kwargs.pop('organizer', self.user),
            **kwargs,
        )

    def test_submit_does_not_conflict_with_itself(self):
        activity = self._activity()
        response = self.client.post(f'/api/activities/{activity.id}/submit/')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['data']['has_conflict'])
        self.assertEqual(response.json()['data']['conflict_details'], [])

    def test_second_overlap_is_warning_before_commit(self):
        first = self._activity('第一个')
        second = self._activity('第二个')
        self.client.post(f'/api/activities/{first.id}/submit/')
        response = self.client.post(f'/api/activities/{second.id}/submit/')
        self.assertEqual(response.status_code, 200)
        data = response.json()['data']
        self.assertTrue(data['has_conflict'])
        self.assertFalse(data['blocking'])
        self.assertTrue(any(c['type'] == 'VENUE_OVERLAP' for c in data['conflict_details']))

    def test_status_cannot_be_patched(self):
        activity = self._activity()
        response = self.client.patch(
            f'/api/activities/{activity.id}/', {'status': 'APPROVED'}, format='json')
        self.assertEqual(response.status_code, 400)
        activity.refresh_from_db()
        self.assertEqual(activity.status, Activity.STATUS_DRAFT)

    def test_approved_activity_cannot_be_edited(self):
        activity = self._activity(status=Activity.STATUS_APPROVED)
        response = self.client.patch(
            f'/api/activities/{activity.id}/', {'name': '改名'}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_approval_blocked_by_committed_overlap_and_can_resolve(self):
        first = self._activity('已通过')
        second = self._activity('待审批')
        first.status = Activity.STATUS_APPROVED
        first.save(update_fields=['status'])
        second.status = Activity.STATUS_PENDING
        second.save(update_fields=['status'])

        admin_client = APIClient()
        admin_client.force_authenticate(self.admin)
        response = admin_client.post(f'/api/activities/{second.id}/approve/', {'remark': ''}, format='json')
        self.assertEqual(response.status_code, 409)
        conflicts = response.json()['data']['conflicts']
        self.assertTrue(any(c['severity'] == 'ERROR' for c in conflicts))

        # 裁决掉所有阻塞冲突后，审批应该通过
        for conflict in conflicts:
            if conflict['severity'] != 'ERROR':
                continue
            log = ConflictResolutionLog.objects.filter(
                activity=second, conflict_type=conflict['type'],
                conflict_with_activity_id=conflict['conflict_activity_id'],
            ).first()
            if log is None:
                log = ConflictResolutionLog.objects.create(
                    activity=second,
                    conflict_with_activity_id=conflict['conflict_activity_id'],
                    conflict_type=conflict['type'], severity=conflict['severity'],
                )
            admin_client.post(
                f'/api/conflict-logs/{log.id}/resolve/',
                {'resolution_result': 'ALLOWED', 'resolution_strategy': 'PRIORITY', 'reason': '协调'},
                format='json',
            )

        response = admin_client.post(f'/api/activities/{second.id}/approve/', {'remark': 'ok'}, format='json')
        self.assertEqual(response.status_code, 200)
        second.refresh_from_db()
        self.assertEqual(second.status, Activity.STATUS_APPROVED)

    def test_two_pending_same_slot_cannot_both_be_approved(self):
        first = self._activity('先提交')
        second = self._activity('后提交')
        self.client.post(f'/api/activities/{first.id}/submit/')
        self.client.post(f'/api/activities/{second.id}/submit/')
        admin_client = APIClient()
        admin_client.force_authenticate(self.admin)

        # 先尝试审批后提交的活动，应被更早的待审批申请阻断
        response = admin_client.post(f'/api/activities/{second.id}/approve/', {'remark': ''}, format='json')
        self.assertEqual(response.status_code, 409)
        self.assertTrue(any(c.get('code') == 'PENDING_COMPETITION'
                            for c in response.json()['data']['conflicts']))

        # 审批先提交的活动，应成功
        response = admin_client.post(f'/api/activities/{first.id}/approve/', {'remark': ''}, format='json')
        self.assertEqual(response.status_code, 200)

        # 再审批后提交的活动，应被已通过活动阻断
        response = admin_client.post(f'/api/activities/{second.id}/approve/', {'remark': ''}, format='json')
        self.assertEqual(response.status_code, 409)

    def test_override_requires_reason_and_logs(self):
        activity = self._activity(status=Activity.STATUS_PENDING)
        other = self._activity('冲突', status=Activity.STATUS_APPROVED, organizer=self.other)
        admin_client = APIClient()
        admin_client.force_authenticate(self.admin)
        response = admin_client.post(f'/api/activities/{activity.id}/override/', {'reason': ''}, format='json')
        self.assertEqual(response.status_code, 400)
        response = admin_client.post(
            f'/api/activities/{activity.id}/override/', {'reason': '校级活动'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(ConflictResolutionLog.objects.filter(
            activity=activity, resolution_result=ConflictResolutionLog.RESULT_ALLOWED).exists())

    def test_equipment_overbooking_is_rejected(self):
        first = self._activity('A')
        second = self._activity('B')
        r1 = self.client.post('/api/activities-equipment/', {
            'activity': first.id, 'equipment': self.equipment.id, 'quantity': 8,
        }, format='json')
        self.assertEqual(r1.status_code, 201)
        r2 = self.client.post('/api/activities-equipment/', {
            'activity': second.id, 'equipment': self.equipment.id, 'quantity': 8,
        }, format='json')
        self.assertIn(r2.status_code, (400, 409))

    def test_equipment_different_time_is_allowed(self):
        first = self._activity('A')
        second = self._activity('B', start=time(18, 0), end=time(20, 0))
        r1 = self.client.post('/api/activities-equipment/', {
            'activity': first.id, 'equipment': self.equipment.id, 'quantity': 8,
        }, format='json')
        r2 = self.client.post('/api/activities-equipment/', {
            'activity': second.id, 'equipment': self.equipment.id, 'quantity': 8,
        }, format='json')
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r2.status_code, 201)

    def test_conflict_precheck_excludes_editing_activity(self):
        activity = self._activity(status=Activity.STATUS_PENDING)
        payload = {
            'venue_id': self.venue.id, 'date': '2026-12-10',
            'start_time': '14:00', 'end_time': '16:00', 'attendees': 30,
        }
        response = self.client.post('/api/conflicts/check/', payload, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['data']['has_conflict'])

        payload['exclude_activity_id'] = activity.id
        response = self.client.post('/api/conflicts/check/', payload, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['data']['has_conflict'])

    def test_maintenance_and_capacity_are_rejected(self):
        self.venue.status = Venue.STATUS_MAINTENANCE
        self.venue.save(update_fields=['status'])
        response = self.client.post('/api/activities/', {
            'name': '维护场地', 'type': 'LECTURE', 'venue': self.venue.id,
            'date': '2026-12-11', 'start_time': '09:00', 'end_time': '10:00', 'attendees': 10,
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('venue', response.json()['data'])

        self.venue.status = Venue.STATUS_AVAILABLE
        self.venue.save(update_fields=['status'])
        response = self.client.post('/api/activities/', {
            'name': '超容量', 'type': 'LECTURE', 'venue': self.venue.id,
            'date': '2026-12-11', 'start_time': '09:00', 'end_time': '10:00', 'attendees': 9999,
        }, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('attendees', response.json()['data'])
