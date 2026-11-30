from django.urls import path, include
from rest_framework.routers import DefaultRouter

from social.views import CommentViewSet, LikeViewSet, FavoriteViewSet

router = DefaultRouter()
router.register('comments', CommentViewSet, basename='comment')
router.register('likes', LikeViewSet, basename='like')
router.register('favorites', FavoriteViewSet, basename='favorite')

urlpatterns = [
    path('', include(router.urls)),
]
