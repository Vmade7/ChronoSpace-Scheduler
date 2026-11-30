from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from users.views import (
    RegisterView, LoginView, LogoutView, ChangePasswordView,
    ResetPasswordView, ProfileView, UserViewSet, LedgerViewSet, LedgerImportView,
)

router = DefaultRouter()
router.register('manage', UserViewSet, basename='user-manage')
router.register('ledger', LedgerViewSet, basename='person-ledger')

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('reset-password/', ResetPasswordView.as_view(), name='reset-password'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('ledger/import/', LedgerImportView.as_view(), name='ledger-import'),
    path('', include(router.urls)),
]
