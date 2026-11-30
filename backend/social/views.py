from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from activities.models import Activity
from notifications.models import notify
from social.models import Comment, Like, Favorite
from social.serializers import CommentSerializer, LikeSerializer, FavoriteSerializer


def _can_view_activity(user, activity):
    if user.is_admin or activity.organizer_id == user.id:
        return True
    return activity.status in (
        Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS, Activity.STATUS_ENDED
    )


class CommentViewSet(viewsets.ModelViewSet):
    """评论：/api/comments/"""
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['activity', 'user']
    ordering_fields = ['created_at']

    def get_queryset(self):
        qs = Comment.objects.select_related('user', 'activity').all()
        if not self.request.user.is_admin:
            qs = qs.filter(
                Q(activity__organizer=self.request.user)
                | Q(activity__status__in=[
                    Activity.STATUS_APPROVED, Activity.STATUS_IN_PROGRESS, Activity.STATUS_ENDED,
                ])
            )
        return qs

    def perform_create(self, serializer):
        activity = serializer.validated_data['activity']
        if not _can_view_activity(self.request.user, activity):
            raise PermissionDenied('无权评论该活动')
        comment = serializer.save(user=self.request.user)
        notify(comment.activity.organizer, 'COMMENT',
               '收到新评论', f'{self.request.user.name} 评论了您的活动「{comment.activity.name}」')

    def perform_update(self, serializer):
        instance = self.get_object()
        if not (self.request.user.is_admin or instance.user_id == self.request.user.id):
            raise PermissionDenied('只能修改自己的评论')
        serializer.save()

    def perform_destroy(self, instance):
        if not (self.request.user.is_admin or instance.user_id == self.request.user.id):
            raise PermissionDenied('只能删除自己的评论')
        instance.delete()


class LikeViewSet(viewsets.ModelViewSet):
    """点赞：/api/likes/ + POST /api/likes/toggle/"""
    serializer_class = LikeSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']
    filterset_fields = ['activity', 'user']

    def get_queryset(self):
        return Like.objects.select_related('user', 'activity').all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        if not (self.request.user.is_admin or instance.user_id == self.request.user.id):
            raise PermissionDenied('只能取消自己的点赞')
        instance.delete()

    @action(detail=False, methods=['post'], url_path='toggle')
    def toggle(self, request):
        """切换点赞状态：已赞则取消，未赞则点赞。"""
        activity_id = request.data.get('activity')
        if not activity_id:
            return Response({'detail': '缺少 activity'}, status=status.HTTP_400_BAD_REQUEST)
        activity = Activity.objects.filter(id=activity_id).first()
        if activity is None:
            return Response({'detail': '活动不存在'}, status=status.HTTP_404_NOT_FOUND)
        if not _can_view_activity(request.user, activity):
            raise PermissionDenied('无权点赞该活动')

        like = Like.objects.filter(activity_id=activity_id, user=request.user).first()
        if like:
            like.delete()
            return Response({'liked': False, 'like_count': Like.objects.filter(activity_id=activity_id).count()})
        like = Like.objects.create(activity_id=activity_id, user=request.user)
        notify(like.activity.organizer, 'LIKE',
               '收到新点赞', f'{request.user.name} 点赞了您的活动「{like.activity.name}」')
        return Response({'liked': True, 'like_count': Like.objects.filter(activity_id=activity_id).count()})


class FavoriteViewSet(viewsets.ModelViewSet):
    """收藏：/api/favorites/ + POST /api/favorites/toggle/"""
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']
    filterset_fields = ['activity', 'user']

    def get_queryset(self):
        return Favorite.objects.select_related('user', 'activity').all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        if not (self.request.user.is_admin or instance.user_id == self.request.user.id):
            raise PermissionDenied('只能取消自己的收藏')
        instance.delete()

    @action(detail=False, methods=['post'], url_path='toggle')
    def toggle(self, request):
        activity_id = request.data.get('activity')
        if not activity_id:
            return Response({'detail': '缺少 activity'}, status=status.HTTP_400_BAD_REQUEST)
        activity = Activity.objects.filter(id=activity_id).first()
        if activity is None:
            return Response({'detail': '活动不存在'}, status=status.HTTP_404_NOT_FOUND)
        if not _can_view_activity(request.user, activity):
            raise PermissionDenied('无权收藏该活动')

        fav = Favorite.objects.filter(activity_id=activity_id, user=request.user).first()
        if fav:
            fav.delete()
            return Response({'favorited': False})
        Favorite.objects.create(activity_id=activity_id, user=request.user)
        return Response({'favorited': True})
