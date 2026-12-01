from rest_framework import serializers

from integrity.models import OrgIntegrityRecord, VenueUsageLog


class OrgIntegrityRecordSerializer(serializers.ModelSerializer):
    organizer_name = serializers.CharField(source='organizer.name', read_only=True)
    organizer_username = serializers.CharField(source='organizer.username', read_only=True)

    class Meta:
        model = OrgIntegrityRecord
        fields = '__all__'


class VenueUsageLogSerializer(serializers.ModelSerializer):
    activity_name = serializers.CharField(source='activity.name', read_only=True)
    venue_name = serializers.CharField(source='venue.name', read_only=True)

    class Meta:
        model = VenueUsageLog
        fields = '__all__'


class UsageConfirmSerializer(serializers.Serializer):
    activity_id = serializers.IntegerField()
    no_show_reason = serializers.CharField(required=False, allow_blank=True)
