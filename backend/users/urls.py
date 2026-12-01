from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from users.views import (
    RegisterView, LoginView, LogoutView, ChangePasswordView,
    VerifyEmailView, ResendVerificationView, PasswordResetRequestView, PasswordResetConfirmView,
    ProfileView, UserViewSet, LedgerViewSet, LedgerImportView,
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
    path('verify-email/<str:token>/', VerifyEmailView.as_view(), name='verify-email'),
    path('resend-verification/', ResendVerificationView.as_view(), name='resend-verification'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path('password-reset/<str:token>/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('ledger/import/', LedgerImportView.as_view(), name='ledger-import'),
    path('', include(router.urls)),
]
