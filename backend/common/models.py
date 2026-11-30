from django.db import models


class BaseModel(models.Model):
    """所有业务实体的公共基类：统一 created_at / updated_at 字段。"""
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        abstract = True
