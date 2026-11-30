"""全局路由：所有业务接口统一挂载在 /api/ 前缀下。"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # 公共基础设施（健康检查、文件/图片上传）
    path('api/common/', include('common.urls')),

    # 用户与认证（注册/登录/退出/改密/找回密码/个人中心）
    path('api/users/', include('users.urls')),

    # 业务模块
    path('api/', include('resources.urls')),
    path('api/', include('activities.urls')),
    path('api/', include('recommend.urls')),
    path('api/', include('integrity.urls')),
    path('api/', include('stats.urls')),
    path('api/', include('audit.urls')),
    path('api/', include('social.urls')),
    path('api/', include('notifications.urls')),
]

# 开发环境：媒体文件（上传的头像/图片/附件）直接由 Django 提供
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
