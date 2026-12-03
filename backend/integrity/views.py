from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from activities.models import Activity
from activities.services import transition
from integrity.models import VenueUsageLog
from integrity.serializers import VenueUsageLogSerializer, UsageConfirmSerializer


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
        if activity.status not in (Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS, Activity.STATUS_ENDED):
            return Response({'detail': '活动尚未通过审批，不能确认使用'}, status=status.HTTP_400_BAD_REQUEST)

        log, _ = VenueUsageLog.objects.get_or_create(
            activity=activity,
            defaults={'venue': activity.venue, 'organizer': activity.organizer},
        )
        if log.status == VenueUsageLog.STATUS_NO_SHOW:
            return Response({'detail': '该活动已标记为爽约'}, status=status.HTTP_400_BAD_REQUEST)
        log.status = VenueUsageLog.STATUS_CONFIRMED
        log.confirmed_at = timezone.now()
        log.actual_start_time = timezone.now()
        log.save()

        # 组织者确认使用后，活动进入“进行中”
        if activity.status == Activity.STATUS_APPROVED:
            ok, msg = transition(activity, Activity.STATUS_IN_PROGRESS, request.user.username)
            if not ok:
                return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)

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
        if activity.status not in (Activity.STATUS_APPROVED, Activity.STATUS_ENDED):
            return Response({'detail': '只有已通过或已结束活动可以标记爽约'}, status=status.HTTP_400_BAD_REQUEST)

        log, _ = VenueUsageLog.objects.get_or_create(
            activity=activity,
            defaults={'venue': activity.venue, 'organizer': activity.organizer},
        )
        log.status = VenueUsageLog.STATUS_NO_SHOW
        log.no_show_reason = serializer.validated_data.get('no_show_reason', '超时未确认')
        log.save()
        return Response(VenueUsageLogSerializer(log).data)


class VenueUsageLogViewSet(viewsets.ReadOnlyModelViewSet):
    """场地使用确认记录查询：/api/usage-logs/"""
    serializer_class = VenueUsageLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'venue', 'organizer']
    search_fields = ['activity__name', 'venue__name', 'organizer__name', 'organizer__username']
    ordering_fields = ['created_at']

    def get_queryset(self):
        qs = VenueUsageLog.objects.select_related('activity', 'venue', 'organizer').order_by('-id')
        if not self.request.user.is_admin:
            qs = qs.filter(organizer=self.request.user)
        return qs
