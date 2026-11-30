from django.urls import path, include
from rest_framework.routers import DefaultRouter

from resources.views import VenueViewSet, EquipmentViewSet, BundleTemplateViewSet

router = DefaultRouter()
router.register('venues', VenueViewSet, basename='venue')
router.register('equipment', EquipmentViewSet, basename='equipment')
router.register('bundles/templates', BundleTemplateViewSet, basename='bundle-template')

urlpatterns = [
    path('', include(router.urls)),
]
