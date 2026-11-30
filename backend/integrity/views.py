from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from activities.models import Activity
from common.permissions import IsAdminUser
from integrity.models import OrgIntegrityRecord, VenueUsageLog, CheckInRecord
from integrity.serializers import (
    OrgIntegrityRecordSerializer, VenueUsageLogSerializer,
    CheckInRecordSerializer, CheckInCreateSerializer, UsageConfirmSerializer,
)
from integrity.services import ensure_record, recalc_integrity, refresh_rankings


class CheckInView(APIView):
    """签到：POST /api/checkin/（防重复 + 服务端时间 + 诚信分联动）"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CheckInCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        activity_id = d['activity_id']
        target_user_id = d.get('user_id') or request.user.id

        # 普通用户只能给自己签到；管理员或本活动组织者可以代签
        activity_for_check = Activity.objects.filter(id=activity_id).select_related('organizer').first()
        can_proxy = request.user.is_admin or (
            activity_for_check and request.user.is_organizer
            and activity_for_check.organizer_id == request.user.id
        )
        if target_user_id != request.user.id and not can_proxy:
            raise PermissionDenied('只能给自己签到')

        activity = Activity.objects.filter(id=activity_id).first()
        if activity is None:
            return Response({'detail': '活动不存在'}, status=status.HTTP_404_NOT_FOUND)
        if activity.status not in (Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS, Activity.STATUS_ENDED):
            return Response({'detail': '活动尚未通过审批，不能签到'}, status=status.HTTP_400_BAD_REQUEST)

        check_status = d['status']
        if check_status != CheckInRecord.STATUS_ON_TIME and not request.user.is_admin:
            raise PermissionDenied('只有管理员可以标记迟到/缺勤')

        target_user = get_user_model().objects.filter(id=target_user_id).first()
        if target_user is None:
            return Response({'detail': '用户不存在'}, status=status.HTTP_404_NOT_FOUND)

        if activity.registration_required and not activity.registrations.filter(
            user_id=target_user_id, status='REGISTERED',
        ).exists():
            return Response({'detail': '该用户未报名此活动，不能签到'}, status=status.HTTP_400_BAD_REQUEST)

        if CheckInRecord.objects.filter(activity_id=activity_id, user_id=target_user_id).exists():
            return Response({'detail': '该用户已签到，无需重复签到'}, status=status.HTTP_400_BAD_REQUEST)

        record = CheckInRecord.objects.create(
            activity_id=activity_id, user_id=target_user_id, status=check_status,
        )
        # 迟到/缺勤联动目标用户的诚信分
        if check_status in (CheckInRecord.STATUS_LATE, CheckInRecord.STATUS_ABSENT):
            recalc_integrity(target_user)

        return Response(CheckInRecordSerializer(record).data, status=status.HTTP_201_CREATED)


class UsageConfirmView(APIView):
    """场地使用确认：POST /api/usage/confirm/"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = UsageConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        activity_id = serializer.validated_data['activity_id']
        activity = Activity.objects.filter(id=activity_id).select_related('organizer', 'venue').first()
        if activity is None:
            return Response({'detail': '活动不存在'}, status=status.HTTP_404_NOT_FOUND)
        if not (request.user.is_admin or (request.user.is_organizer and activity.organizer_id == request.user.id)):
            raise PermissionDenied('只能确认自己活动的场地使用')
        if activity.venue_id is None:
            return Response({'detail': '活动未绑定场地，无法确认使用'}, status=status.HTTP_400_BAD_REQUEST)
        if activity.status not in (Activity.STATUS_IN_PROGRESS, Activity.STATUS_ENDED):
            return Response({'detail': '活动未开始或未结束，不能确认使用'}, status=status.HTTP_400_BAD_REQUEST)

        log, _ = VenueUsageLog.objects.get_or_create(
            activity=activity,
            defaults={'venue': activity.venue, 'organizer': activity.organizer},
        )
        if log.status == VenueUsageLog.STATUS_NO_SHOW:
            return Response({'detail': '该活动已标记为爽约'}, status=status.HTTP_400_BAD_REQUEST)
        log.status = VenueUsageLog.STATUS_CONFIRMED
        log.confirmed_at = timezone.now()
        log.save()
        recalc_integrity(activity.organizer)
        return Response(VenueUsageLogSerializer(log).data)


class UsageNoShowView(APIView):
    """标记爽约：POST /api/usage/no-show/"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = UsageConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        activity_id = serializer.validated_data['activity_id']
        activity = Activity.objects.filter(id=activity_id).select_related('organizer', 'venue').first()
        if activity is None:
            return Response({'detail': '活动不存在'}, status=status.HTTP_404_NOT_FOUND)
        if not (request.user.is_admin or (request.user.is_organizer and activity.organizer_id == request.user.id)):
            raise PermissionDenied('只能标记自己活动的爽约')
        if activity.venue_id is None:
            return Response({'detail': '活动未绑定场地，无法标记爽约'}, status=status.HTTP_400_BAD_REQUEST)
        if activity.status != Activity.STATUS_ENDED:
            return Response({'detail': '只有已结束活动可以标记爽约'}, status=status.HTTP_400_BAD_REQUEST)

        log, _ = VenueUsageLog.objects.get_or_create(
            activity=activity,
            defaults={'venue': activity.venue, 'organizer': activity.organizer},
        )
        log.status = VenueUsageLog.STATUS_NO_SHOW
        log.no_show_reason = serializer.validated_data.get('no_show_reason', '超时未确认')
        log.save()
        recalc_integrity(activity.organizer)
        return Response(VenueUsageLogSerializer(log).data)


class IntegrityDetailView(APIView):
    """诚信分详情：GET /api/integrity/{userId}/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if not request.user.is_admin and request.user.id != int(pk):
            return Response({'detail': '无权查看他人诚信分'}, status=status.HTTP_403_FORBIDDEN)
        user = get_user_model().objects.get(pk=pk)
        record = ensure_record(user)
        recalc_integrity(user)
        record.refresh_from_db()
        return Response(OrgIntegrityRecordSerializer(record).data)


class IntegrityRankingView(APIView):
    """诚信分排名：GET /api/integrity/ranking/（管理员）"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        refresh_rankings()
        qs = OrgIntegrityRecord.objects.select_related('organizer').order_by('-integrity_score')
        return Response(OrgIntegrityRecordSerializer(qs, many=True).data)


class IntegrityBlacklistView(APIView):
    """黑名单查询：GET /api/integrity/blacklist/"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = OrgIntegrityRecord.objects.filter(is_blacklisted=True).select_related('organizer')
        return Response(OrgIntegrityRecordSerializer(qs, many=True).data)


class CheckInRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """签到记录查询：/api/checkin-records/"""
    serializer_class = CheckInRecordSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['activity', 'user', 'status']
    search_fields = ['user__username', 'user__name', 'activity__name']
    ordering_fields = ['check_in_time']

    def get_queryset(self):
        qs = CheckInRecord.objects.select_related('user', 'activity').all()
        if not self.request.user.is_admin:
            qs = qs.filter(user=self.request.user)
        return qs


class VenueUsageLogViewSet(viewsets.ReadOnlyModelViewSet):
    """场地使用确认记录查询：/api/usage-logs/"""
    serializer_class = VenueUsageLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'venue', 'organizer']
    ordering_fields = ['created_at']

    def get_queryset(self):
        qs = VenueUsageLog.objects.select_related('activity', 'venue', 'organizer').all()
        if not self.request.user.is_admin:
            qs = qs.filter(organizer=self.request.user)
        return qs
