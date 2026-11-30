from django.urls import path, include
from rest_framework.routers import DefaultRouter

from integrity.views import (
    CheckInView, UsageConfirmView, UsageNoShowView, IntegrityDetailView,
    IntegrityRankingView, IntegrityBlacklistView, CheckInRecordViewSet,
    VenueUsageLogViewSet,
)

router = DefaultRouter()
router.register('checkin-records', CheckInRecordViewSet, basename='checkin-record')
router.register('usage-logs', VenueUsageLogViewSet, basename='usage-log')

urlpatterns = [
    path('checkin/', CheckInView.as_view(), name='checkin'),
    path('usage/confirm/', UsageConfirmView.as_view(), name='usage-confirm'),
    path('usage/no-show/', UsageNoShowView.as_view(), name='usage-no-show'),
    path('integrity/ranking/', IntegrityRankingView.as_view(), name='integrity-ranking'),
    path('integrity/blacklist/', IntegrityBlacklistView.as_view(), name='integrity-blacklist'),
    path('integrity/<int:pk>/', IntegrityDetailView.as_view(), name='integrity-detail'),
    path('', include(router.urls)),
]
