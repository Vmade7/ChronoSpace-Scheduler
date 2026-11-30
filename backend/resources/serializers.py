from rest_framework import serializers

from resources.models import Venue, Equipment, BundleTemplate


class VenueSerializer(serializers.ModelSerializer):
    equipment_score = serializers.FloatField(read_only=True)

    class Meta:
        model = Venue
        fields = '__all__'
        read_only_fields = ['status_updated_at']


class EquipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Equipment
        fields = '__all__'


class BundleTemplateSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source='item.name', read_only=True)

    class Meta:
        model = BundleTemplate
        fields = '__all__'
