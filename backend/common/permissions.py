"""细粒度权限控制。

- 普通用户：查看/发布/编辑自己的活动、使用推荐、签到、查看个人统计。
- 管理员：审批活动、查看所有活动、资源/用户/审计/统计/系统配置管理。
"""
from rest_framework.permissions import BasePermission, SAFE_METHODS
from django.contrib.auth import get_user_model

User = get_user_model()


class IsAdminUser(BasePermission):
    """仅管理员可访问。"""
    message = '需要管理员权限'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.ROLE_ADMIN
        )


class IsOwnerOrAdmin(BasePermission):
    """对象级权限：本人或管理员可操作（用于"只能编辑自己的活动"）。"""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.role == User.ROLE_ADMIN:
            return True
        # 尝试获取对象归属者字段
        owner = getattr(obj, 'organizer', None) or getattr(obj, 'user', None) or getattr(obj, 'creator', None)
        return owner == request.user


class IsAdminOrReadOnly(BasePermission):
    """写操作仅管理员，读操作允许已登录用户。"""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.ROLE_ADMIN
        )


class IsOrganizerOrAdmin(BasePermission):
    """组织者能力或管理员。用于“发布活动/管理自己的活动/绑定设备”等。"""
    message = '需要组织者权限，请联系管理员授权'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_admin or request.user.is_organizer)
        )


class IsOwnerOrganizerOrAdmin(BasePermission):
    """对象级：本人且具备组织者能力，或管理员。"""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.is_admin:
            return True
        if not request.user.is_organizer:
            return False
        owner = getattr(obj, 'organizer', None) or getattr(obj, 'user', None) or getattr(obj, 'creator', None)
        return owner == request.user
