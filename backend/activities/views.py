from django.db import transaction
from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from activities.conflicts import (
    blocking_conflicts,
    conflicts_to_activities,
    detect_conflicts,
    equipment_reserved_quantity,
    log_conflicts,
)
from activities.models import (
    Activity, ActivityEquipment, ActivityStateHistory, ConflictResolutionLog,
)
from activities.serializers import (
    ActivitySerializer, ActivityEquipmentSerializer,
    ActivityStateHistorySerializer, ConflictCheckSerializer,
    ConflictResolutionLogSerializer, OverrideConflictSerializer,
    ResolveConflictSerializer,
)
from activities.services import (
    auto_complete_due_activities, can_delete, can_edit,
    release_confirmed_equipment, transition,
)
from activities.registration_services import notify_registrants
from audit.services import log as audit_log
from common.permissions import IsAdminUser, IsOrganizerOrAdmin
from integrity.services import ensure_usage_log
from notifications.models import notify
from resources.models import Equipment


def _is_manager(user, activity):
    if not (user and user.is_authenticated):
        return False
    if user.is_admin:
        return True
    return bool(user.is_organizer and activity.organizer_id == user.id)


class ActivityViewSet(viewsets.ModelViewSet):
    """活动管理：/api/activities/

    普通用户：管理自己的活动；管理员：管理全部活动。
    """
    serializer_class = ActivitySerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    filterset_fields = ['status', 'type', 'venue', 'date']
    search_fields = ['name', 'contact_name', 'description', 'venue__name', 'organizer__name', 'organizer__username']
    ordering_fields = ['date', 'start_time', 'attendees', 'created_at']

    def get_permissions(self):
        # 发布/编辑/撤回/取消：需要组织者能力；审批/强制通过/解锁：仅管理员
        if self.action in ('create', 'update', 'partial_update', 'destroy',
                           'submit', 'withdraw', 'cancel'):
            return [IsAuthenticated(), IsOrganizerOrAdmin()]
        if self.action in ('approve', 'reject', 'override', 'unlock'):
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get_queryset(self):
        # 惰性触发：到结束时间的活动自动完结（无需外部 cron 也能生效）
        auto_complete_due_activities()
        qs = Activity.objects.select_related('venue', 'organizer').prefetch_related(
            'activity_equipment__equipment',
        )
        if self.request.user.is_admin:
            return qs
        # 管理动作只看自己的；普通浏览/详情可看公开活动
        if self.action in ('list', 'update', 'partial_update', 'destroy', 'submit',
                           'withdraw', 'cancel', 'conflicts'):
            return qs.filter(organizer=self.request.user)
        return qs.filter(
            Q(organizer=self.request.user)
            | Q(status__in=[Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS, Activity.STATUS_ENDED])
        )

    # ===================== CRUD 守卫 =====================

    def _organizer_blockers(self, activity):
        details = detect_conflicts(activity, include_equipment=False)
        return [c for c in details
                if c['type'] == 'ORGANIZER_OVERLAP'
                and c['severity'] == 'ERROR'
                and not c.get('resolved')]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        candidate = Activity(organizer=request.user, **serializer.validated_data)
        blockers = self._organizer_blockers(candidate)
        if blockers:
            raise ValidationError({
                'detail': '组织者在同一时段已有已通过/进行中的活动',
                'conflicts': blockers,
            })
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        if 'status' in request.data or 'approval_remark' in request.data:
            return Response(
                {'detail': '状态和审批意见不能通过编辑接口修改，请使用对应的状态流转动作'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not can_edit(instance, request.user):
            return Response(
                {'detail': '只有草稿或待审批活动可以编辑；已通过活动请先撤回或走变更审批'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)

        # 用一份临时对象检查“组织者同时段”冲突，避免保存后才发现
        candidate = Activity.objects.select_related('venue', 'organizer').get(pk=instance.pk)
        for key, value in serializer.validated_data.items():
            setattr(candidate, key, value)
        blockers = self._organizer_blockers(candidate)
        if blockers:
            raise ValidationError({
                'detail': '组织者在同一时段已有已通过/进行中的活动',
                'conflicts': blockers,
            })
        return super().update(request, *args, partial=partial, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if not can_delete(instance, request.user):
            return Response(
                {'detail': '只有草稿可以删除；其他状态请使用“取消”保留审计记录'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user, status=Activity.STATUS_DRAFT)

    @action(detail=False, methods=['get'])
    def public(self, request):
        """公开活动列表（首页/活动浏览）：已通过或进行中的活动。"""
        qs = Activity.objects.filter(
            status__in=[Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS]
        ).select_related('venue', 'organizer')
        qs = self.filter_queryset(qs)
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(ActivitySerializer(page, many=True, context={'request': request}).data)
        return Response(ActivitySerializer(qs, many=True, context={'request': request}).data)

    # ===================== 状态机流转动作 =====================

    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        """草稿 -> 待审批（含类型化冲突检测；允许带警告进入人工审核）。"""
        activity = self.get_object()
        if activity.status not in (Activity.STATUS_DRAFT, Activity.STATUS_REJECTED):
            return Response({'detail': '只有草稿或已驳回活动可以提交审核'}, status=status.HTTP_400_BAD_REQUEST)
        if not can_edit(activity, request.user):
            return Response({'detail': '活动已被锁定或无组织者权限'}, status=status.HTTP_403_FORBIDDEN)

        if activity.status == Activity.STATUS_REJECTED:
            ok, msg = transition(activity, Activity.STATUS_DRAFT, request.user.username, '驳回后重新编辑')
            if not ok:
                return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)
        ok, msg = transition(activity, Activity.STATUS_PENDING, request.user.username)
        if not ok:
            return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)

        details = detect_conflicts(activity)
        log_conflicts(activity, details)
        # 重新读一次，拿到刚写入的 log_id
        details = detect_conflicts(activity)
        legacy = conflicts_to_activities(details)
        return Response({
            'message': msg,
            'has_conflict': bool(details),
            'blocking': bool(blocking_conflicts(details)),
            'conflicts': ActivitySerializer(legacy, many=True).data,
            'conflict_details': details,
        })

    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def approve(self, request, pk=None):
        activity = self.get_object()
        if activity.status != Activity.STATUS_PENDING:
            return Response({'detail': '只有待审批活动可以审批'}, status=status.HTTP_400_BAD_REQUEST)

        details = detect_conflicts(activity, for_approval=True)
        blockers = blocking_conflicts(details)
        if blockers:
            log_conflicts(activity, blockers)
            details = detect_conflicts(activity, for_approval=True)
            blockers = blocking_conflicts(details)
            return Response({
                'detail': '存在未裁决的严重冲突或更早的待审批申请，无法直接审批通过；请先裁决、处理更早申请或使用强制通过',
                'code': 'CONFLICT_BLOCKED',
                'conflicts': blockers,
            }, status=status.HTTP_409_CONFLICT)

        remark = request.data.get('remark', '')
        ok, msg = transition(activity, Activity.STATUS_APPROVED, request.user.username, remark)
        if not ok:
            return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)
        activity.approval_remark = remark
        activity.save(update_fields=['approval_remark', 'updated_at'])
        ensure_usage_log(activity)
        ensure_usage_log(activity)
        notify(activity.organizer, 'APPROVAL', '活动审批通过', f'您的活动「{activity.name}」已审批通过')
        warnings = [c for c in details if c['severity'] == 'WARNING' and not c.get('resolved')]
        return Response({'message': msg, 'warnings': warnings})

    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def override(self, request, pk=None):
        """强制通过：必须填写理由，写冲突日志 + 审计。"""
        serializer = OverrideConflictSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data['reason'].strip()
        if not reason:
            return Response({'detail': '强制通过必须填写理由'}, status=status.HTTP_400_BAD_REQUEST)

        activity = self.get_object()
        if activity.status != Activity.STATUS_PENDING:
            return Response({'detail': '只有待审批活动可以强制通过'}, status=status.HTTP_400_BAD_REQUEST)

        details = detect_conflicts(activity, for_approval=True)
        blockers = blocking_conflicts(details)
        pending_blocks = [c for c in blockers if c.get('code') == 'PENDING_COMPETITION']
        if pending_blocks:
            return Response({
                'detail': '存在更早的待审批申请，请先处理该申请，不能强制通过',
                'code': 'PENDING_COMPETITION',
                'conflicts': pending_blocks,
            }, status=status.HTTP_409_CONFLICT)
        if not blockers:
            return Response({'detail': '当前没有严重冲突，直接审批通过即可'}, status=status.HTTP_400_BAD_REQUEST)

        ok, msg = transition(activity, Activity.STATUS_APPROVED, request.user.username, reason)
        if not ok:
            return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)
        activity.approval_remark = reason
        activity.save(update_fields=['approval_remark', 'updated_at'])
        log_conflicts(
            activity, blockers,
            result=ConflictResolutionLog.RESULT_ALLOWED,
            strategy=ConflictResolutionLog.STRATEGY_MANUAL,
            reason=reason,
            resolved_by=request.user.username,
        )
        audit_log(
            operator=request.user.username,
            operation='OVERRIDE',
            target_type='ACTIVITY',
            target_id=activity.id,
            before={'status': Activity.STATUS_PENDING, 'conflicts': blockers},
            after={'status': Activity.STATUS_APPROVED, 'reason': reason},
            request=request,
        )
        notify(activity.organizer, 'APPROVAL', '活动审批通过（强制）', f'您的活动「{activity.name}」已强制通过：{reason}')
        return Response({'message': msg, 'overridden': len(blockers), 'conflicts': blockers})

    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def reject(self, request, pk=None):
        activity = self.get_object()
        remark = request.data.get('remark', '')
        ok, msg = transition(activity, Activity.STATUS_REJECTED, request.user.username, remark)
        if not ok:
            return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)
        activity.approval_remark = remark
        activity.save(update_fields=['approval_remark', 'updated_at'])
        notify(activity.organizer, 'APPROVAL', '活动审批被驳回', f'您的活动「{activity.name}」被驳回：{remark}')
        return Response({'message': msg})

    @action(detail=True, methods=['post'])
    def change(self, request, pk=None):
        """已通过活动变更时间/场地：重新检测冲突，成功后通知报名者。"""
        activity = self.get_object()
        if not _is_manager(request.user, activity):
            return Response({'detail': '无权变更该活动'}, status=status.HTTP_403_FORBIDDEN)
        if activity.status not in (Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS):
            return Response({'detail': '只有已通过/进行中的活动可以走变更流程'}, status=status.HTTP_400_BAD_REQUEST)
        old = {'date': str(activity.date), 'start': str(activity.start_time), 'end': str(activity.end_time), 'venue': activity.venue_id}
        serializer = self.get_serializer(activity, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        candidate = Activity.objects.select_related('venue', 'organizer').get(pk=activity.pk)
        for key, value in serializer.validated_data.items():
            setattr(candidate, key, value)
        blockers = blocking_conflicts(detect_conflicts(candidate, for_approval=True))
        if blockers:
            return Response({
                'detail': '变更后的时间或场地存在冲突，请先调整',
                'code': 'CHANGE_CONFLICT_BLOCKED',
                'conflicts': blockers,
            }, status=status.HTTP_409_CONFLICT)
        serializer.save()
        new = {'date': str(activity.date), 'start': str(activity.start_time), 'end': str(activity.end_time), 'venue': activity.venue_id}
        if old != new:
            notify_registrants(
                activity, '活动时间/地点变更',
                f'你报名的活动「{activity.name}」时间或地点有调整，请重新确认安排。',
            )
            audit_log(
                operator=request.user.username, operation='UPDATE', target_type='ACTIVITY',
                target_id=activity.id, before=old, after=new, request=request,
            )
        return Response(ActivitySerializer(activity).data)

    @action(detail=True, methods=['post'])
    def withdraw(self, request, pk=None):
        activity = self.get_object()
        if not can_edit(activity, request.user):
            return Response({'detail': '活动已被锁定或无组织者权限'}, status=status.HTTP_403_FORBIDDEN)
        ok, msg = transition(activity, Activity.STATUS_WITHDRAWN, request.user.username)
        if not ok:
            return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'message': msg})

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        activity = self.get_object()
        if not request.user.is_admin:
            if activity.is_locked or not request.user.is_organizer:
                return Response({'detail': '活动已被锁定或无组织者权限'}, status=status.HTTP_403_FORBIDDEN)
        ok, msg = transition(activity, Activity.STATUS_CANCELLED, request.user.username)
        if not ok:
            return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)
        release_confirmed_equipment(activity)
        notify_registrants(
            activity, '活动已取消',
            f'你报名的活动「{activity.name}」已被取消，请留意后续安排。',
        )
        # 管理员代取消他人活动时，通知上传者（组织者自行取消无需提醒）
        if request.user.id != activity.organizer_id:
            notify(activity.organizer, 'SYSTEM', '活动已取消',
                   f'您的活动「{activity.name}」已被管理员取消')
        return Response({'message': msg})

    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def unlock(self, request, pk=None):
        """管理员接管锁定草稿：解除锁定。"""
        activity = self.get_object()
        activity.is_locked = False
        activity.locked_reason = ''
        activity.save(update_fields=['is_locked', 'locked_reason', 'updated_at'])
        audit_log(
            operator=request.user.username, operation='UPDATE', target_type='ACTIVITY',
            target_id=activity.id, after={'is_locked': False}, request=request,
        )
        return Response({'message': '已解除锁定，管理员可继续处理'}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def state_log(self, request, pk=None):
        activity = self.get_object()
        qs = ActivityStateHistory.objects.filter(activity=activity)
        return Response(ActivityStateHistorySerializer(qs, many=True).data)

    @action(detail=True, methods=['get'])
    def conflicts(self, request, pk=None):
        """活动当前冲突详情：GET /api/activities/{id}/conflicts/"""
        activity = self.get_object()
        details = detect_conflicts(activity, for_approval=activity.status == Activity.STATUS_PENDING)
        return Response({
            'has_conflict': bool(details),
            'blocking': bool(blocking_conflicts(details)),
            'conflicts': details,
        })


class ConflictCheckView(APIView):
    """冲突预检：POST /api/conflicts/check/

    兼容旧字段 conflicts（Activity 列表），同时返回类型化 conflict_details。
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ConflictCheckSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        candidate = Activity(
            venue_id=d.get('venue_id'),
            date=d['date'],
            start_time=d['start_time'],
            end_time=d['end_time'],
            attendees=d.get('attendees') or 0,
            organizer=request.user,
        )
        details = detect_conflicts(
            candidate,
            include_equipment=False,
            exclude_activity_id=d.get('exclude_activity_id'),
        )
        legacy = conflicts_to_activities(details)
        return Response({
            'has_conflict': bool(details),
            'blocking': bool(blocking_conflicts(details)),
            'conflicts': ActivitySerializer(legacy, many=True).data,
            'conflict_details': details,
        })


class ActivityEquipmentViewSet(viewsets.ModelViewSet):
    """资源捆绑：活动设备关联 /api/activities-equipment/"""
    serializer_class = ActivityEquipmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = ActivityEquipment.objects.select_related('activity', 'equipment').order_by('-id')
        if not self.request.user.is_admin:
            qs = qs.filter(activity__organizer=self.request.user)
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        activity = serializer.validated_data['activity']
        equipment = serializer.validated_data['equipment']
        quantity = serializer.validated_data.get('quantity', 1)

        if not _is_manager(request.user, activity):
            raise PermissionDenied('只能给自己的活动绑定设备')
        if not can_edit(activity):
            return Response({'detail': '只有草稿或待审批活动可以调整设备'}, status=status.HTTP_400_BAD_REQUEST)
        if equipment.status != Equipment.STATUS_AVAILABLE:
            return Response({'detail': f'设备【{equipment.name}】当前不可用'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            # 锁设备行，避免两个请求同时通过库存检查
            equipment = Equipment.objects.select_for_update().get(pk=equipment.pk)
            reserved = equipment_reserved_quantity(
                equipment.pk, activity.date, activity.start_time, activity.end_time,
                exclude_activity_id=activity.pk,
            )
            if reserved + quantity > equipment.total_count:
                return Response({
                    'detail': f'设备同时段不足：已占用 {reserved}，申请 {quantity}，总量 {equipment.total_count}',
                    'code': 'EQUIPMENT_SHORTAGE',
                    'reserved': reserved,
                    'total': equipment.total_count,
                }, status=status.HTTP_409_CONFLICT)
            if ActivityEquipment.objects.filter(activity=activity, equipment=equipment).exists():
                return Response({'detail': '该设备已绑定到此活动，请直接修改数量'}, status=status.HTTP_400_BAD_REQUEST)

            ae = ActivityEquipment.objects.create(
                activity=activity, equipment=equipment,
                quantity=quantity, status=ActivityEquipment.STATUS_PENDING,
            )
        return Response(ActivityEquipmentSerializer(ae).data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        current = self.get_object()
        new_activity = serializer.validated_data.get('activity', current.activity)
        if not (_is_manager(self.request.user, current.activity) and _is_manager(self.request.user, new_activity)):
            raise PermissionDenied('只能调整自己活动的设备')
        if current.status != ActivityEquipment.STATUS_PENDING:
            raise ValidationError({'detail': '已出库或已归还的设备不能直接修改，请先归还后重新绑定'})
        if not can_edit(current.activity):
            raise ValidationError({'detail': '活动当前状态不允许调整设备'})
        if current.status != ActivityEquipment.STATUS_PENDING:
            raise ValidationError({'detail': '已出库或已归还的设备不能直接修改，请先归还后重新绑定'})
        if not can_edit(current.activity):
            raise ValidationError({'detail': '活动当前状态不允许调整设备'})
        serializer.save()

    def perform_destroy(self, instance):
        if not _is_manager(self.request.user, instance.activity):
            raise PermissionDenied('只能删除自己活动的设备')
        if instance.status == ActivityEquipment.STATUS_CONFIRMED:
            raise ValidationError({'detail': '已出库的设备不能直接删除，请先归还'})
        if instance.status == ActivityEquipment.STATUS_CONFIRMED:
            raise ValidationError({'detail': '已出库的设备不能直接删除，请先归还'})
        instance.delete()

    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """确认出库：PENDING -> CONFIRMED，扣减库存（带二次校验）。"""
        ae = self.get_object()
        if not _is_manager(request.user, ae.activity):
            raise PermissionDenied('只能确认自己活动的设备')
        if ae.status != ActivityEquipment.STATUS_PENDING:
            return Response({'detail': '只有待确认状态的设备才能出库'}, status=status.HTTP_400_BAD_REQUEST)
        if ae.activity.status not in (Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS):
            return Response({'detail': '活动尚未审批通过，不能出库设备'}, status=status.HTTP_400_BAD_REQUEST)
        if ae.activity.status not in (Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS):
            return Response({'detail': '活动尚未审批通过，不能出库设备'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            equipment = Equipment.objects.select_for_update().get(pk=ae.equipment_id)
            reserved = equipment_reserved_quantity(
                equipment.pk, ae.activity.date, ae.activity.start_time, ae.activity.end_time,
                exclude_activity_id=ae.activity_id,
            )
            if reserved + ae.quantity > equipment.total_count or equipment.available_count < ae.quantity:
                return Response({
                    'detail': '设备库存不足，无法出库',
                    'code': 'EQUIPMENT_SHORTAGE',
                    'available': equipment.available_count,
                    'requested': ae.quantity,
                }, status=status.HTTP_409_CONFLICT)
            equipment.available_count -= ae.quantity
            equipment.save(update_fields=['available_count', 'updated_at'])
            ae.status = ActivityEquipment.STATUS_CONFIRMED
            ae.save(update_fields=['status', 'updated_at'])
        return Response(ActivityEquipmentSerializer(ae).data)

    @action(detail=True, methods=['post'])
    def return_equipment(self, request, pk=None):
        """归还设备：CONFIRMED -> RETURNED，恢复库存。"""
        ae = self.get_object()
        if not _is_manager(request.user, ae.activity):
            raise PermissionDenied('只能归还自己活动的设备')
        if ae.status != ActivityEquipment.STATUS_CONFIRMED:
            return Response({'detail': '只有已出库状态的设备才能归还'}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            equipment = Equipment.objects.select_for_update().get(pk=ae.equipment_id)
            equipment.available_count = min(equipment.total_count, equipment.available_count + ae.quantity)
            equipment.save(update_fields=['available_count', 'updated_at'])
            ae.status = ActivityEquipment.STATUS_RETURNED
            ae.save(update_fields=['status', 'updated_at'])
        return Response(ActivityEquipmentSerializer(ae).data)


class ConflictResolutionLogViewSet(viewsets.ReadOnlyModelViewSet):
    """冲突裁决台：/api/conflict-logs/"""
    serializer_class = ConflictResolutionLogSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['activity', 'resolution_result', 'conflict_type', 'severity']
    ordering_fields = ['created_at']

    def get_queryset(self):
        qs = ConflictResolutionLog.objects.select_related(
            'activity', 'conflict_with_activity'
        ).order_by('-created_at')
        if not self.request.user.is_admin:
            qs = qs.filter(activity__organizer=self.request.user)
        return qs

    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def resolve(self, request, pk=None):
        log = self.get_object()
        if log.resolution_result != ConflictResolutionLog.RESULT_PENDING_MANUAL:
            return Response({'detail': '该冲突已裁决，不能重复裁决'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ResolveConflictSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        reason = (data.get('reason') or '').strip()

        log.resolution_result = data['resolution_result']
        log.resolution_strategy = data['resolution_strategy']
        log.reason = reason or log.reason
        log.resolved_by = request.user.username
        log.save(update_fields=['resolution_result', 'resolution_strategy', 'reason', 'resolved_by', 'updated_at'])

        if data['resolution_result'] == ConflictResolutionLog.RESULT_REJECTED:
            activity = log.activity
            if activity.status == Activity.STATUS_PENDING:
                transition(activity, Activity.STATUS_REJECTED, request.user.username, reason or '冲突裁决驳回')
                notify(activity.organizer, 'APPROVAL', '活动审批被驳回', f'您的活动「{activity.name}」因冲突被驳回：{reason}')

        audit_log(
            operator=request.user.username,
            operation='RESOLVE',
            target_type='ACTIVITY',
            target_id=log.activity_id,
            before={'resolution_result': ConflictResolutionLog.RESULT_PENDING_MANUAL},
            after={
                'resolution_result': data['resolution_result'],
                'conflict_type': log.conflict_type,
                'reason': reason,
            },
            request=request,
        )
        return Response(ConflictResolutionLogSerializer(log).data)
