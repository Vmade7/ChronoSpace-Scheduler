from rest_framework import viewsets

from common.permissions import IsAdminOrReadOnly, IsAdminUser
from resources.models import Venue, Equipment, BundleTemplate
from resources.serializers import VenueSerializer, EquipmentSerializer, BundleTemplateSerializer


class VenueViewSet(viewsets.ModelViewSet):
    """场地管理：/api/venues/"""
    queryset = Venue.objects.all().order_by('id')
    serializer_class = VenueSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ['type', 'status']
    search_fields = ['name', 'code', 'location']
    ordering_fields = ['capacity', 'created_at']


class EquipmentViewSet(viewsets.ModelViewSet):
    """设备管理：/api/equipment/"""
    queryset = Equipment.objects.all().order_by('id')
    serializer_class = EquipmentSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ['type', 'status']
    search_fields = ['name', 'code', 'location']
    ordering_fields = ['total_count', 'available_count', 'created_at']


class BundleTemplateViewSet(viewsets.ModelViewSet):
    """捆绑模板管理：/api/bundles/templates/"""
    queryset = BundleTemplate.objects.prefetch_related('items__equipment').order_by('id')
    serializer_class = BundleTemplateSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ['venue_type', 'item_type']
    search_fields = ['name']
