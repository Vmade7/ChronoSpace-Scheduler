from django.db import models

from common.models import BaseModel
from activities.models import Activity


class Comment(BaseModel):
    """评论（加分项：评论）。"""
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='comments')
    content = models.TextField('评论内容')

    class Meta:
        db_table = 'comments'
        verbose_name = '评论'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username}: {self.content[:20]}'


class Like(BaseModel):
    """点赞（加分项：点赞）。"""
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='likes')

    class Meta:
        db_table = 'likes'
        verbose_name = '点赞'
        verbose_name_plural = verbose_name
        constraints = [
            models.UniqueConstraint(fields=['activity', 'user'], name='unique_like'),
        ]

    def __str__(self):
        return f'{self.user.username} likes {self.activity.name}'


class Favorite(BaseModel):
    """收藏（加分项：收藏）。"""
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='favorites')
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='favorites')

    class Meta:
        db_table = 'favorites'
        verbose_name = '收藏'
        verbose_name_plural = verbose_name
        constraints = [
            models.UniqueConstraint(fields=['activity', 'user'], name='unique_favorite'),
        ]

    def __str__(self):
        return f'{self.user.username} favorites {self.activity.name}'
