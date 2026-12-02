from django.urls import path, include
from rest_framework.routers import DefaultRouter

from integrity.views import (
    UsageConfirmView, UsageNoShowView, VenueUsageLogViewSet,
)

router = DefaultRouter()
router.register('usage-logs', VenueUsageLogViewSet, basename='usage-log')

urlpatterns = [
    path('usage/confirm/', UsageConfirmView.as_view(), name='usage-confirm'),
    path('usage/no-show/', UsageNoShowView.as_view(), name='usage-no-show'),
    path('', include(router.urls)),
]
