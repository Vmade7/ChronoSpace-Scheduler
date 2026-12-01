from django.urls import path

from stats.views import (
    DashboardSummaryView, VenueUsageStatsView, VenueUsageSummaryView, EquipmentUsageStatsView,
    PeakHoursStatsView, DeptSummaryView, MyStatsView, ExportActivitiesView,
    GovernanceStatsView, ExportConflictsView,
)

urlpatterns = [
    path('stats/dashboard/', DashboardSummaryView.as_view(), name='stats-dashboard'),
    path('stats/venue-usage/', VenueUsageStatsView.as_view(), name='stats-venue-usage'),
    path('stats/venue-usage/summary/', VenueUsageSummaryView.as_view(), name='stats-venue-usage-summary'),
    path('stats/equipment-usage/', EquipmentUsageStatsView.as_view(), name='stats-equipment-usage'),
    path('stats/peak-hours/', PeakHoursStatsView.as_view(), name='stats-peak-hours'),
    path('stats/dept-summary/', DeptSummaryView.as_view(), name='stats-dept-summary'),
    path('stats/my-summary/', MyStatsView.as_view(), name='stats-my-summary'),
    path('stats/governance/', GovernanceStatsView.as_view(), name='stats-governance'),
    path('export/activities/', ExportActivitiesView.as_view(), name='export-activities'),
    path('export/conflicts/', ExportConflictsView.as_view(), name='export-conflicts'),
]
