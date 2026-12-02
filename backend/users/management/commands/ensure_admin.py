from django.core.management.base import BaseCommand

from users.services import ensure_admin_account


class Command(BaseCommand):
    help = '从 ADMIN_USERNAME/ADMIN_PASSWORD 环境变量创建或更新管理员账号'

    def handle(self, *args, **options):
        user, created = ensure_admin_account()
        action = '创建' if created else '更新'
        self.stdout.write(self.style.SUCCESS(f'管理员已{action}：{user.username}'))
