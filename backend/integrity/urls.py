from django.urls import path, include
from rest_framework.routers import DefaultRouter

from integrity.views import (
    UsageConfirmView, UsageNoShowView, IntegrityDetailView,
    IntegrityRankingView, IntegrityBlacklistView, VenueUsageLogViewSet,
)

router = DefaultRouter()
router.register('usage-logs', VenueUsageLogViewSet, basename='usage-log')

urlpatterns = [
    path('usage/confirm/', UsageConfirmView.as_view(), name='usage-confirm'),
    path('usage/no-show/', UsageNoShowView.as_view(), name='usage-no-show'),
    path('integrity/ranking/', IntegrityRankingView.as_view(), name='integrity-ranking'),
    path('integrity/blacklist/', IntegrityBlacklistView.as_view(), name='integrity-blacklist'),
    path('integrity/<int:pk>/', IntegrityDetailView.as_view(), name='integrity-detail'),
    path('', include(router.urls)),
]
