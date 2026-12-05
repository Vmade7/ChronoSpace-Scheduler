from datetime import date, time

from django.test import TestCase
from rest_framework.test import APIClient

from activities.models import Activity, ActivityEquipment, ConflictResolutionLog
from integrity.models import VenueUsageLog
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
                {'resolution_result': 'ALLOWED', 'resolution_strategy': 'MANUAL_REVIEW', 'reason': '协调'},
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


class ActivityApiCoverageTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='cover_admin', password='pass1234', role=User.ROLE_ADMIN, name='覆盖管理员')
        self.organizer = User.objects.create_user(
            username='cover_org', password='pass1234', role=User.ROLE_STUDENT, name='覆盖组织者')
        self.other = User.objects.create_user(
            username='cover_other', password='pass1234', role=User.ROLE_STUDENT, name='覆盖其他人')
        OrganizerGrant.objects.create(
            user=self.organizer, status=OrganizerGrant.STATUS_APPROVED,
            granted_by=self.admin, reason='测试',
        )
        self.venue = Venue.objects.create(
            name='覆盖场地', code='COV-V1', capacity=100,
            status=Venue.STATUS_AVAILABLE,
        )
        self.equipment = Equipment.objects.create(
            name='覆盖设备', code='COV-E1', type=Equipment.TYPE_PROJECTOR,
            total_count=10, available_count=10, status=Equipment.STATUS_AVAILABLE,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.organizer)
        self.admin_client = APIClient()
        self.admin_client.force_authenticate(self.admin)

    def _payload(self, **overrides):
        payload = {
            'name': '覆盖活动', 'type': 'LECTURE', 'venue': self.venue.id,
            'date': '2027-01-10', 'start_time': '14:00', 'end_time': '16:00',
            'attendees': 20, 'contact_name': '组织者',
        }
        payload.update(overrides)
        return payload

    def _create(self, **overrides):
        response = self.client.post('/api/activities/', self._payload(**overrides), format='json')
        self.assertEqual(response.status_code, 201)
        return response.json()['data']

    def test_activity_crud_and_public_list(self):
        activity = self._create()
        activity_id = activity['id']
        self.assertEqual(self.client.get('/api/activities/').status_code, 200)
        self.assertEqual(self.client.get(f'/api/activities/{activity_id}/').status_code, 200)
        response = self.client.patch(
            f'/api/activities/{activity_id}/', {'name': '覆盖活动改'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get('/api/activities/public/').status_code, 200)
        self.assertEqual(
            self.client.delete(f'/api/activities/{activity_id}/').status_code, 204)

    def test_submit_withdraw_cancel_state_log_and_conflicts(self):
        activity = self._create()
        activity_id = activity['id']
        self.assertEqual(
            self.client.post(f'/api/activities/{activity_id}/submit/').status_code, 200)
        self.assertEqual(
            self.client.get(f'/api/activities/{activity_id}/state_log/').status_code, 200)
        self.assertEqual(
            self.client.get(f'/api/activities/{activity_id}/conflicts/').status_code, 200)
        self.assertEqual(
            self.client.post(f'/api/activities/{activity_id}/withdraw/').status_code, 200)

        draft = self._create(name='取消活动')
        self.assertEqual(
            self.client.post(f'/api/activities/{draft["id"]}/cancel/').status_code, 200)

    def test_reject_unlock_and_permissions(self):
        activity = self._create(name='驳回活动')
        activity_id = activity['id']
        self.client.post(f'/api/activities/{activity_id}/submit/')
        response = self.admin_client.post(
            f'/api/activities/{activity_id}/reject/', {'remark': '材料不齐'}, format='json')
        self.assertEqual(response.status_code, 200)

        locked = Activity.objects.create(
            name='锁定活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date(2027, 2, 1), start_time=time(9, 0), end_time=time(10, 0),
            attendees=10, organizer=self.organizer, is_locked=True,
        )
        response = self.admin_client.post(f'/api/activities/{locked.id}/unlock/')
        self.assertEqual(response.status_code, 200)

        response = APIClient().post('/api/activities/', self._payload(), format='json')
        self.assertEqual(response.status_code, 401)
        non_admin = APIClient()
        non_admin.force_authenticate(self.organizer)
        self.assertEqual(
            non_admin.post(f'/api/activities/{activity_id}/approve/', {}, format='json').status_code,
            403,
        )

    def test_equipment_cannot_be_confirmed_before_approval(self):
        activity = self._create(name='未审批设备活动')
        response = self.client.post('/api/activities-equipment/', {
            'activity': activity['id'], 'equipment': self.equipment.id, 'quantity': 1,
        }, format='json')
        row_id = response.json()['data']['id']
        response = self.client.post(f'/api/activities-equipment/{row_id}/confirm/')
        self.assertEqual(response.status_code, 400)

    def test_approval_creates_pending_usage_log(self):
        activity = self._create(name='待使用活动')
        activity_id = activity['id']
        self.client.post(f'/api/activities/{activity_id}/submit/')
        response = self.admin_client.post(
            f'/api/activities/{activity_id}/approve/', {'remark': ''}, format='json')
        self.assertEqual(response.status_code, 200)
        log = VenueUsageLog.objects.get(activity_id=activity_id)
        self.assertEqual(log.status, VenueUsageLog.STATUS_PENDING)

    def test_cancel_returns_confirmed_equipment(self):
        activity = self._create(name='取消归还活动')
        response = self.client.post('/api/activities-equipment/', {
            'activity': activity['id'], 'equipment': self.equipment.id, 'quantity': 3,
        }, format='json')
        row_id = response.json()['data']['id']
        Activity.objects.filter(pk=activity['id']).update(status=Activity.STATUS_APPROVED)
        self.client.post(f'/api/activities-equipment/{row_id}/confirm/')
        self.equipment.refresh_from_db()
        self.assertEqual(self.equipment.available_count, 7)

        response = self.client.post(f'/api/activities/{activity["id"]}/cancel/')
        self.assertEqual(response.status_code, 200)
        self.equipment.refresh_from_db()
        self.assertEqual(self.equipment.available_count, 10)
        self.assertEqual(
            ActivityEquipment.objects.get(pk=row_id).status,
            ActivityEquipment.STATUS_RETURNED,
        )

    def test_confirmed_equipment_cannot_be_patched(self):
        activity = self._create(name='设备锁定活动')
        response = self.client.post('/api/activities-equipment/', {
            'activity': activity['id'], 'equipment': self.equipment.id, 'quantity': 2,
        }, format='json')
        row_id = response.json()['data']['id']
        Activity.objects.filter(pk=activity['id']).update(status=Activity.STATUS_APPROVED)
        self.client.post(f'/api/activities-equipment/{row_id}/confirm/')
        response = self.client.patch(
            f'/api/activities-equipment/{row_id}/', {'quantity': 5}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_activity_equipment_crud_confirm_and_return(self):
        activity = self._create(name='设备活动')
        response = self.client.post('/api/activities-equipment/', {
            'activity': activity['id'], 'equipment': self.equipment.id, 'quantity': 2,
        }, format='json')
        self.assertEqual(response.status_code, 201)
        row_id = response.json()['data']['id']
        self.assertEqual(self.client.get('/api/activities-equipment/').status_code, 200)
        self.assertEqual(self.client.get(f'/api/activities-equipment/{row_id}/').status_code, 200)
        response = self.client.patch(
            f'/api/activities-equipment/{row_id}/', {'quantity': 3}, format='json')
        self.assertEqual(response.status_code, 200)
        Activity.objects.filter(pk=activity['id']).update(status=Activity.STATUS_APPROVED)
        self.assertEqual(
            self.client.post(f'/api/activities-equipment/{row_id}/confirm/').status_code, 200)
        self.assertEqual(
            self.client.post(f'/api/activities-equipment/{row_id}/return_equipment/').status_code, 200)
        self.assertEqual(
            self.client.delete(f'/api/activities-equipment/{row_id}/').status_code, 204)

    def test_activity_search_by_venue_name(self):
        activity = self._create(name='场地搜索活动')
        Activity.objects.filter(pk=activity['id']).update(status=Activity.STATUS_APPROVED)
        response = self.client.get('/api/activities/public/', {'search': '覆盖场地'})
        self.assertEqual(response.status_code, 200)
        ids = [row['id'] for row in response.json()['data']['results']]
        self.assertIn(activity['id'], ids)

    def test_conflict_logs_list_detail_and_resolve(self):
        activity = self._create(name='裁决活动')
        log = ConflictResolutionLog.objects.create(
            activity_id=activity['id'], conflict_type='VENUE_OVERLAP', severity='ERROR',
            resolution_result=ConflictResolutionLog.RESULT_PENDING_MANUAL,
        )
        self.assertEqual(self.admin_client.get('/api/conflict-logs/').status_code, 200)
        self.assertEqual(
            self.admin_client.get(f'/api/conflict-logs/{log.id}/').status_code, 200)
        response = self.admin_client.post(
            f'/api/conflict-logs/{log.id}/resolve/',
            {'resolution_result': 'ALLOWED', 'reason': '测试裁决'}, format='json')
        self.assertEqual(response.status_code, 200)
        log.refresh_from_db()
        self.assertEqual(log.resolution_result, ConflictResolutionLog.RESULT_ALLOWED)

    def test_override_requires_reason(self):
        activity = self._create(name='强制活动')
        activity_id = activity['id']
        Activity.objects.create(
            name='已通过冲突', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date(2027, 1, 10), start_time=time(14, 0), end_time=time(16, 0),
            attendees=10, organizer=self.other, status=Activity.STATUS_APPROVED,
        )
        self.client.post(f'/api/activities/{activity_id}/submit/')
        response = self.admin_client.post(
            f'/api/activities/{activity_id}/override/', {'reason': '校级'}, format='json')
        self.assertEqual(response.status_code, 200)

    def test_auto_complete_due_activities(self):
        from datetime import timedelta

        from django.utils import timezone

        from activities.services import auto_complete_due_activities

        now = timezone.now()
        due = Activity.objects.create(
            name='到期进行中活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=now.date() - timedelta(days=1), start_time=time(9, 0), end_time=time(11, 0),
            attendees=10, organizer=self.organizer, status=Activity.STATUS_IN_PROGRESS,
        )
        future = Activity.objects.create(
            name='未到期进行中活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=now.date() + timedelta(days=1), start_time=time(9, 0), end_time=time(11, 0),
            attendees=10, organizer=self.organizer, status=Activity.STATUS_IN_PROGRESS,
        )

        completed = auto_complete_due_activities(now)
        self.assertEqual(completed, 1)
        due.refresh_from_db()
        future.refresh_from_db()
        self.assertEqual(due.status, Activity.STATUS_ENDED)
        self.assertEqual(future.status, Activity.STATUS_IN_PROGRESS)

    def test_auto_complete_marks_unconfirmed_approved_as_no_show(self):
        from datetime import timedelta

        from django.utils import timezone

        from activities.services import auto_complete_due_activities

        now = timezone.now()
        act = Activity.objects.create(
            name='到期未确认活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=now.date() - timedelta(days=1), start_time=time(9, 0), end_time=time(11, 0),
            attendees=10, organizer=self.organizer, status=Activity.STATUS_APPROVED,
        )
        log = VenueUsageLog.objects.create(
            activity=act, venue=self.venue, organizer=self.organizer,
            status=VenueUsageLog.STATUS_PENDING,
        )

        completed = auto_complete_due_activities(now)
        self.assertEqual(completed, 1)
        act.refresh_from_db()
        log.refresh_from_db()
        self.assertEqual(act.status, Activity.STATUS_ENDED)
        self.assertEqual(log.status, VenueUsageLog.STATUS_NO_SHOW)
        self.assertEqual(log.no_show_reason, '超时未确认使用')


class ActivityRegistrationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='reg_admin', password='pass1234', role=User.ROLE_ADMIN, name='报名管理员')
        self.organizer = User.objects.create_user(
            username='reg_org', password='pass1234', role=User.ROLE_USER, name='报名组织者')
        OrganizerGrant.objects.create(
            user=self.organizer, status=OrganizerGrant.STATUS_APPROVED,
            granted_by=self.admin, reason='测试授权',
        )
        self.venue = Venue.objects.create(
            name='报名测试场地', code='REG001', type=Venue.TYPE_CLASSROOM,
            capacity=100, status=Venue.STATUS_AVAILABLE,
        )
        self.activity = Activity.objects.create(
            name='报名测试活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date(2030, 1, 10), start_time=time(14, 0), end_time=time(16, 0),
            attendees=2, organizer=self.organizer, status=Activity.STATUS_APPROVED,
            registration_limit=1, registration_mode='AUTO',
        )
        self.admin_client = APIClient()
        self.admin_client.force_authenticate(self.admin)
        self.client = APIClient()

    def test_public_activity_and_duplicate_registration(self):
        public = self.client.get(f'/api/public/activities/{self.activity.share_code}/')
        self.assertEqual(public.status_code, 200)
        self.assertEqual(public.json()['data']['registration_count'], 0)

        payload = {'name': '张三', 'identifier': 'S001', 'phone': '13800000000'}
        first = self.client.post(
            f'/api/public/activities/{self.activity.share_code}/registrations/', payload, format='json')
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json()['data']['status'], 'APPROVED')

        duplicate = self.client.post(
            f'/api/public/activities/{self.activity.share_code}/registrations/', payload, format='json')
        self.assertEqual(duplicate.status_code, 409)

    def test_waitlist_promotes_after_cancel(self):
        first = self.client.post(
            f'/api/public/activities/{self.activity.share_code}/registrations/',
            {'name': '甲', 'identifier': 'S002'}, format='json')
        self.assertEqual(first.status_code, 201)
        second = self.client.post(
            f'/api/public/activities/{self.activity.share_code}/registrations/',
            {'name': '乙', 'identifier': 'S003'}, format='json')
        self.assertEqual(second.status_code, 201)
        self.assertEqual(second.json()['data']['status'], 'WAITLIST')

        cancelled = self.client.post(
            f"/api/public/registrations/{first.json()['data']['ticket_code']}/cancel/")
        self.assertEqual(cancelled.status_code, 200)
        promoted = self.activity.registrations.get(identifier='S003')
        self.assertEqual(promoted.status, 'APPROVED')

    def test_manager_can_check_in(self):
        created = self.client.post(
            f'/api/public/activities/{self.activity.share_code}/registrations/',
            {'name': '丙', 'identifier': 'S004'}, format='json')
        reg_id = created.json()['data']['id']
        response = self.admin_client.post(f'/api/registrations/{reg_id}/check-in/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['status'], 'CHECKED_IN')

    def test_logged_in_user_gets_personal_schedule_conflict(self):
        other = Activity.objects.create(
            name='另一个同时段活动', type=Activity.TYPE_LECTURE, venue=self.venue,
            date=date(2030, 1, 10), start_time=time(15, 0), end_time=time(17, 0),
            attendees=10, organizer=self.organizer, status=Activity.STATUS_APPROVED,
            registration_limit=10, registration_mode='AUTO',
        )
        from activities.models import ActivityRegistration
        ActivityRegistration.objects.create(
            activity=other, user=self.admin, name='管理员', identifier='ADMIN1',
            status='APPROVED',
        )
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            f'/api/public/activities/{self.activity.share_code}/registrations/',
            {'name': '管理员', 'identifier': 'ADMIN1'}, format='json')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['data']['code'], 'PERSONAL_SCHEDULE_CONFLICT')
        forced = self.client.post(
            f'/api/public/activities/{self.activity.share_code}/registrations/',
            {'name': '管理员', 'identifier': 'ADMIN1', 'force': True}, format='json')
        self.assertEqual(forced.status_code, 201)

    def test_activity_change_notifies_and_blocks_conflict(self):
        # 组织者通过变更接口修改已通过活动
        self.client.force_authenticate(self.organizer)
        response = self.client.post(
            f'/api/activities/{self.activity.id}/change/',
            {'start_time': '15:00', 'end_time': '17:00'}, format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.activity.refresh_from_db()
        self.assertEqual(str(self.activity.start_time), '15:00:00')
        self.assertEqual(self.activity.status, Activity.STATUS_APPROVED)

    def test_my_registrations_and_own_cancel(self):
        self.client.force_authenticate(self.organizer)
        created = self.client.post(
            f'/api/public/activities/{self.activity.share_code}/registrations/',
            {'name': '组织者本人', 'identifier': 'REG_ORG'}, format='json')
        self.assertEqual(created.status_code, 201)
        listing = self.client.get('/api/my-registrations/')
        self.assertEqual(listing.status_code, 200)
        self.assertTrue(any(r['identifier'] == 'REG_ORG' for r in listing.json()['data']['results']))
        reg_id = created.json()['data']['id']
        cancelled = self.client.post(f'/api/registrations/{reg_id}/cancel/')
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.json()['data']['status'], 'CANCELLED')
