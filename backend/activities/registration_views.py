"""活动报名 API：公开分享页 + 组织者名单/审核/核销。"""
from io import BytesIO

from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from openpyxl import Workbook
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from activities.models import Activity, ActivityRegistration
from activities.registration_services import (
    RegistrationError, approve, cancel, check_in, register, reject,
)
from activities.serializers import (
    ActivityCheckInSerializer, ActivityRegistrationSerializer,
    PublicActivitySerializer, RegistrationCreateSerializer,
    RegistrationRejectSerializer,
)
from audit.services import log as audit_log


def _manager(user, activity):
    return bool(user and user.is_authenticated and (
        user.is_admin or (user.is_organizer and activity.organizer_id == user.id)
    ))


def _activity_or_404(pk):
    return get_object_or_404(Activity.objects.select_related('venue', 'organizer'), pk=pk)


def _registration_or_404(pk):
    return get_object_or_404(
        ActivityRegistration.objects.select_related('activity', 'activity__venue', 'user'), pk=pk,
    )


def _error(exc: RegistrationError):
    payload = {'detail': exc.message, 'code': exc.code}
    if exc.conflicts:
        payload['conflicts'] = exc.conflicts
    return Response(payload, status=exc.http_status)


class PublicActivityView(APIView):
    """GET /api/public/activities/<share_code>/ 无需登录。"""
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, share_code):
        activity = get_object_or_404(
            Activity.objects.select_related('venue', 'organizer'),
            share_code=share_code,
            status__in=[Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS],
        )
        return Response(PublicActivitySerializer(activity).data)


class PublicRegistrationView(APIView):
    """POST /api/public/activities/<share_code>/registrations/"""
    permission_classes = [AllowAny]

    def post(self, request, share_code):
        activity = get_object_or_404(
            Activity.objects.select_related('venue', 'organizer'),
            share_code=share_code,
            status__in=[Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS],
        )
        serializer = RegistrationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            registration = register(
                activity, data,
                user=request.user if request.user.is_authenticated else None,
                force=data.get('force', False),
            )
        except RegistrationError as exc:
            return _error(exc)
        return Response(
            ActivityRegistrationSerializer(registration).data,
            status=status.HTTP_201_CREATED,
        )


class PublicRegistrationDetailView(APIView):
    """GET /api/public/registrations/<ticket_code>/"""
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, ticket_code):
        registration = get_object_or_404(
            ActivityRegistration.objects.select_related('activity', 'activity__venue'), ticket_code=ticket_code,
        )
        return Response(ActivityRegistrationSerializer(registration).data)


class PublicRegistrationCancelView(APIView):
    """POST /api/public/registrations/<ticket_code>/cancel/"""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, ticket_code):
        registration = get_object_or_404(
            ActivityRegistration.objects.select_related('activity'), ticket_code=ticket_code,
        )
        try:
            cancelled = cancel(registration)
        except RegistrationError as exc:
            return _error(exc)
        return Response(ActivityRegistrationSerializer(cancelled).data)


class MyRegistrationsView(APIView):
    """GET /api/my-registrations/ 当前用户报名记录。"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = ActivityRegistration.objects.filter(
            Q(user=request.user) | Q(identifier__iexact=request.user.username)
        ).select_related('activity', 'activity__venue').distinct().order_by('-created_at')
        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        counts = {
            'total': qs.count(),
            'approved': qs.filter(status__in=[
                ActivityRegistration.STATUS_APPROVED, ActivityRegistration.STATUS_CHECKED_IN,
            ]).count(),
            'waitlist': qs.filter(status=ActivityRegistration.STATUS_WAITLIST).count(),
            'checked': qs.filter(status=ActivityRegistration.STATUS_CHECKED_IN).count(),
        }
        return Response({
            'counts': counts,
            'results': ActivityRegistrationSerializer(qs, many=True).data,
        })


class ActivityRegistrationListView(APIView):
    """GET /api/activities/<pk>/registrations/ 组织者/管理员。"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        activity = _activity_or_404(pk)
        if not _manager(request.user, activity):
            return Response({'detail': '无权查看该活动报名'}, status=status.HTTP_403_FORBIDDEN)
        qs = activity.registrations.select_related('user', 'activity').order_by('created_at')
        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return Response({
            'activity': PublicActivitySerializer(activity).data,
            'results': ActivityRegistrationSerializer(qs, many=True).data,
        })


class ActivityRegistrationActionView(APIView):
    """POST /api/registrations/<pk>/<action>/  action=approve/reject/cancel/check-in"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk, action):
        registration = _registration_or_404(pk)
        is_own_cancel = action == 'cancel' and registration.user_id == request.user.id
        if not is_own_cancel and not _manager(request.user, registration.activity):
            return Response({'detail': '无权操作该报名'}, status=status.HTTP_403_FORBIDDEN)
        try:
            if action == 'approve':
                registration = approve(registration)
            elif action == 'reject':
                serializer = RegistrationRejectSerializer(data=request.data)
                serializer.is_valid(raise_exception=True)
                registration = reject(registration, serializer.validated_data.get('reason', ''))
            elif action == 'cancel':
                registration = cancel(registration)
            elif action == 'check-in':
                registration = check_in(registration)
            else:
                return Response({'detail': '不支持的操作'}, status=status.HTTP_400_BAD_REQUEST)
        except RegistrationError as exc:
            return _error(exc)
        audit_log(
            operator=request.user.username, operation='UPDATE', target_type='REGISTRATION',
            target_id=registration.id, after={'action': action, 'status': registration.status}, request=request,
        )
        return Response(ActivityRegistrationSerializer(registration).data)


class ActivityCheckInView(APIView):
    """POST /api/activities/<pk>/check-in/  扫码/输入凭证核销。"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        activity = _activity_or_404(pk)
        if not _manager(request.user, activity):
            return Response({'detail': '无权核销该活动'}, status=status.HTTP_403_FORBIDDEN)
        serializer = ActivityCheckInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        registration = get_object_or_404(
            ActivityRegistration, activity=activity, ticket_code=serializer.validated_data['ticket_code'],
        )
        try:
            registration = check_in(registration)
        except RegistrationError as exc:
            return _error(exc)
        return Response(ActivityRegistrationSerializer(registration).data)


class ActivityRegistrationExportView(APIView):
    """GET /api/activities/<pk>/registrations/export/ 导出报名名单。"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        activity = _activity_or_404(pk)
        if not _manager(request.user, activity):
            return Response({'detail': '无权导出该活动报名'}, status=status.HTTP_403_FORBIDDEN)
        wb = Workbook()
        ws = wb.active
        ws.title = '报名名单'
        ws.append(['姓名', '学号/工号', '手机号', '邮箱', '状态', '备注', '报名时间'])
        for r in activity.registrations.order_by('created_at'):
            ws.append([
                r.name, r.identifier, r.phone, r.email,
                r.get_status_display(), r.remark,
                r.created_at.strftime('%Y-%m-%d %H:%M') if r.created_at else '',
            ])
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="registrations_{activity.id}.xlsx"'
        return response
