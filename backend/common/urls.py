from django.urls import path

from common.views import HealthView, UploadView

urlpatterns = [
    path('health/', HealthView.as_view(), name='health'),
    path('upload/', UploadView.as_view(), name='upload'),
]
