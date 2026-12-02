from rest_framework import serializers

from integrity.models import VenueUsageLog


class VenueUsageLogSerializer(serializers.ModelSerializer):
    activity_name = serializers.CharField(source='activity.name', read_only=True)
    venue_name = serializers.CharField(source='venue.name', read_only=True)

    class Meta:
        model = VenueUsageLog
        fields = '__all__'


class UsageConfirmSerializer(serializers.Serializer):
    activity_id = serializers.IntegerField()
    no_show_reason = serializers.CharField(required=False, allow_blank=True)
