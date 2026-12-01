from django.db import models

from common.models import BaseModel


class Notification(BaseModel):
    """消息通知（加分项：消息通知）。"""
    TYPE_APPROVAL = 'APPROVAL'
    TYPE_COMMENT = 'COMMENT'
    TYPE_LIKE = 'LIKE'
    TYPE_SYSTEM = 'SYSTEM'
    TYPE_AUTHORIZATION = 'AUTHORIZATION'
    TYPE_CHOICES = (
        (TYPE_APPROVAL, '审批'),
        (TYPE_COMMENT, '评论'),
        (TYPE_LIKE, '点赞'),
        (TYPE_SYSTEM, '系统'),
        (TYPE_AUTHORIZATION, '授权'),
    )

    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField('通知类型', max_length=20, choices=TYPE_CHOICES, default=TYPE_SYSTEM)
    title = models.CharField('标题', max_length=200)
    content = models.TextField('内容', blank=True, default='')
    is_read = models.BooleanField('是否已读', default=False)

    class Meta:
        db_table = 'notifications'
        verbose_name = '消息通知'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username}: {self.title}'


def notify(user, type_, title, content=''):
    """发送通知的快捷函数。"""
    Notification.objects.create(user=user, type=type_, title=title, content=content)
