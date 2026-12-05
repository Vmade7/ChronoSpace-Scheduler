from django.urls import path, include
from rest_framework.routers import DefaultRouter

from activities.views import (
    ActivityViewSet, ActivityEquipmentViewSet, ConflictCheckView,
    ConflictResolutionLogViewSet,
)
from activities.registration_views import (
    ActivityCheckInView, ActivityRegistrationActionView,
    ActivityRegistrationExportView, ActivityRegistrationListView,
    MyRegistrationsView, PublicActivityView, PublicRegistrationCancelView,
    PublicRegistrationDetailView, PublicRegistrationView,
)

router = DefaultRouter()
router.register('activities', ActivityViewSet, basename='activity')
router.register('activities-equipment', ActivityEquipmentViewSet, basename='activity-equipment')
router.register('conflict-logs', ConflictResolutionLogViewSet, basename='conflict-log')

urlpatterns = [
    path('conflicts/check/', ConflictCheckView.as_view(), name='conflict-check'),

    # 公开报名页（无需登录）
    path('public/activities/<str:share_code>/', PublicActivityView.as_view(), name='public-activity'),
    path('public/activities/<str:share_code>/registrations/', PublicRegistrationView.as_view(), name='public-registration'),
    path('public/registrations/<str:ticket_code>/', PublicRegistrationDetailView.as_view(), name='public-registration-detail'),
    path('public/registrations/<str:ticket_code>/cancel/', PublicRegistrationCancelView.as_view(), name='public-registration-cancel'),
    path('my-registrations/', MyRegistrationsView.as_view(), name='my-registrations'),

    # 组织者报名管理
    path('activities/<int:pk>/registrations/', ActivityRegistrationListView.as_view(), name='activity-registrations'),
    path('activities/<int:pk>/registrations/export/', ActivityRegistrationExportView.as_view(), name='activity-registrations-export'),
    path('activities/<int:pk>/check-in/', ActivityCheckInView.as_view(), name='activity-check-in'),
    path('registrations/<int:pk>/<str:action>/', ActivityRegistrationActionView.as_view(), name='registration-action'),

    path('', include(router.urls)),
]
