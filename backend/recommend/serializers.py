from rest_framework import serializers


class RecommendSerializer(serializers.Serializer):
    date = serializers.DateField()
    duration = serializers.IntegerField(min_value=1, max_value=8)
    attendees = serializers.IntegerField(min_value=1)
    venue_type = serializers.CharField(required=False, allow_blank=True)
    equipment = serializers.CharField(required=False, allow_blank=True, help_text='逗号分隔，如 projector,sound')
    policy = serializers.ChoiceField(
        choices=['balanced', 'efficiency', 'fairness'],
        required=False, default='balanced',
    )
