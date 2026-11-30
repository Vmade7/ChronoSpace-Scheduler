from django.urls import path, include
from rest_framework.routers import DefaultRouter

from activities.views import (
    ActivityViewSet, ActivityEquipmentViewSet, ConflictCheckView,
    ConflictResolutionLogViewSet,
)

router = DefaultRouter()
router.register('activities', ActivityViewSet, basename='activity')
router.register('activities-equipment', ActivityEquipmentViewSet, basename='activity-equipment')
router.register('conflict-logs', ConflictResolutionLogViewSet, basename='conflict-log')

urlpatterns = [
    path('conflicts/check/', ConflictCheckView.as_view(), name='conflict-check'),
    path('', include(router.urls)),
]
