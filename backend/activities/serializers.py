from rest_framework import serializers

from activities.models import (
    Activity, ActivityEquipment, ActivityRegistration, ActivityStateHistory, ConflictResolutionLog,
)


class ActivitySerializer(serializers.ModelSerializer):
    venue_name = serializers.CharField(source='venue.name', read_only=True)
    organizer_name = serializers.CharField(source='organizer.name', read_only=True)
    registration_count = serializers.SerializerMethodField()
    is_registered = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = '__all__'
        # 状态只能通过 submit/approve/reject/... 动作修改，禁止 PATCH 直改
        read_only_fields = [
            'organizer', 'status', 'state_updated_at', 'approval_remark',
            'is_locked', 'locked_reason', 'created_at', 'updated_at',
        ]

    def get_registration_count(self, obj):
        return obj.registrations.filter(status=ActivityRegistration.STATUS_REGISTERED).count()

    def get_is_registered(self, obj):
        request = self.context.get('request')
        if not request or not request.user or not request.user.is_authenticated:
            return False
        return obj.registrations.filter(
            user=request.user, status=ActivityRegistration.STATUS_REGISTERED,
        ).exists()

    def validate(self, attrs):
        instance = self.instance
        venue = attrs.get('venue', getattr(instance, 'venue', None))
        attendees = attrs.get('attendees', getattr(instance, 'attendees', 0))
        start = attrs.get('start_time', getattr(instance, 'start_time', None))
        end = attrs.get('end_time', getattr(instance, 'end_time', None))
        date = attrs.get('date', getattr(instance, 'date', None))

        errors = {}
        if start and end and start >= end:
            errors['end_time'] = '结束时间必须晚于开始时间'
        if attendees is not None and attendees < 1:
            errors['attendees'] = '参与人数至少为 1'
        if date and start and end:
            # 单场活动最长 12 小时，避免误填
            start_minutes = start.hour * 60 + start.minute
            end_minutes = end.hour * 60 + end.minute
            if end_minutes - start_minutes > 12 * 60:
                errors['end_time'] = '单场活动时长不能超过 12 小时'

        if venue is not None:
            if venue.status != venue.STATUS_AVAILABLE:
                errors['venue'] = f'场地【{venue.name}】当前为“{venue.get_status_display()}”，不可预约'
            elif venue.capacity and attendees and attendees > venue.capacity:
                errors['attendees'] = f'预计人数 {attendees} 超过场地容量 {venue.capacity}'

        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class ActivityRegistrationSerializer(serializers.ModelSerializer):
    activity_name = serializers.CharField(source='activity.name', read_only=True)
    venue_name = serializers.CharField(source='activity.venue.name', read_only=True, default='')
    date = serializers.DateField(source='activity.date', read_only=True)
    start_time = serializers.TimeField(source='activity.start_time', read_only=True)
    end_time = serializers.TimeField(source='activity.end_time', read_only=True)
    user_name = serializers.CharField(source='user.name', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = ActivityRegistration
        fields = '__all__'
        read_only_fields = ['user', 'status', 'cancelled_at']


class ActivityEquipmentSerializer(serializers.ModelSerializer):
    equipment_name = serializers.CharField(source='equipment.name', read_only=True)
    equipment_type = serializers.CharField(source='equipment.type', read_only=True)

    class Meta:
        model = ActivityEquipment
        fields = '__all__'
        read_only_fields = ['status']

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError('申请数量至少为 1')
        return value


class ActivityStateHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityStateHistory
        fields = '__all__'


class ConflictResolutionLogSerializer(serializers.ModelSerializer):
    activity_name = serializers.CharField(source='activity.name', read_only=True)
    conflict_with_activity_name = serializers.SerializerMethodField()

    class Meta:
        model = ConflictResolutionLog
        fields = '__all__'

    def get_conflict_with_activity_name(self, obj):
        return obj.conflict_with_activity.name if obj.conflict_with_activity else ''


class ConflictCheckSerializer(serializers.Serializer):
    venue_id = serializers.IntegerField(required=False, allow_null=True)
    date = serializers.DateField()
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    attendees = serializers.IntegerField(required=False, min_value=0, default=0)
    exclude_activity_id = serializers.IntegerField(required=False, allow_null=True)

    def validate(self, attrs):
        if attrs['start_time'] >= attrs['end_time']:
            raise serializers.ValidationError({'end_time': '结束时间必须晚于开始时间'})
        return attrs


class OverrideConflictSerializer(serializers.Serializer):
    reason = serializers.CharField(help_text='强制通过的理由，必填')


class ResolveConflictSerializer(serializers.Serializer):
    resolution_result = serializers.ChoiceField(
        choices=[ConflictResolutionLog.RESULT_ALLOWED, ConflictResolutionLog.RESULT_REJECTED]
    )
    resolution_strategy = serializers.ChoiceField(
        choices=[c[0] for c in ConflictResolutionLog.STRATEGY_CHOICES],
        default=ConflictResolutionLog.STRATEGY_MANUAL,
    )
    reason = serializers.CharField(required=False, allow_blank=True)
