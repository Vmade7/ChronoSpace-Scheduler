"""账号初始化服务：容器每次启动都从环境变量同步管理员账号。"""
import os

from users.models import User


def ensure_admin_account():
    username = (os.environ.get('ADMIN_USERNAME') or 'admin').strip()
    password = (os.environ.get('ADMIN_PASSWORD') or 'admin123').strip()
    email = (os.environ.get('ADMIN_EMAIL') or 'admin@example.com').strip().lower()
    name = (os.environ.get('ADMIN_NAME') or '系统管理员').strip()

    user = User.objects.filter(username=username).first()
    created = False
    if user is None:
        user = User.objects.create_superuser(
            username=username,
            password=password,
            email=email,
            role=User.ROLE_ADMIN,
            name=name,
            is_email_verified=True,
        )
        created = True
    else:
        user.role = User.ROLE_ADMIN
        user.name = name
        user.email = email
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.is_email_verified = True
        if password:
            user.set_password(password)
        user.save()
    return user, created
