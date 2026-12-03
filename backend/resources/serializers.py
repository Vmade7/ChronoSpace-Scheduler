from django.db import transaction
from rest_framework import serializers

from resources.models import Venue, Equipment, BundleTemplate, BundleTemplateItem


class VenueSerializer(serializers.ModelSerializer):
    equipment_score = serializers.FloatField(read_only=True)

    class Meta:
        model = Venue
        fields = '__all__'
        read_only_fields = ['status_updated_at']

    def validate_code(self, value):
        # 空编号统一存 NULL；否则 MySQL 唯一索引只允许存在一个空字符串
        if value is None:
            return None
        value = value.strip()
        return value or None


class EquipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Equipment
        fields = '__all__'


class BundleTemplateItemSerializer(serializers.ModelSerializer):
    equipment_name = serializers.CharField(source='equipment.name', read_only=True)
    equipment_type = serializers.CharField(source='equipment.type', read_only=True)

    class Meta:
        model = BundleTemplateItem
        fields = ['id', 'equipment', 'equipment_name', 'equipment_type', 'quantity', 'is_required']

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError('默认数量至少为 1')
        return value


class BundleTemplateSerializer(serializers.ModelSerializer):
    items = BundleTemplateItemSerializer(many=True)

    class Meta:
        model = BundleTemplate
        fields = ['id', 'name', 'venue_type', 'item_type', 'items', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError('至少选择一个设备')
        equipment_ids = [item['equipment'].id for item in value]
        if len(equipment_ids) != len(set(equipment_ids)):
            raise serializers.ValidationError('同一设备不能重复添加')
        return value

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop('items')
        template = BundleTemplate.objects.create(**validated_data)
        BundleTemplateItem.objects.bulk_create([
            BundleTemplateItem(template=template, **item) for item in items
        ])
        return template

    @transaction.atomic
    def update(self, instance, validated_data):
        items = validated_data.pop('items', None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if items is not None:
            instance.items.all().delete()
            BundleTemplateItem.objects.bulk_create([
                BundleTemplateItem(template=instance, **item) for item in items
            ])
        return instance
