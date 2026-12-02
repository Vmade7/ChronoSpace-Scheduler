import os
import time

from django.core.management.base import BaseCommand
from django.db import connections
from django.db.utils import OperationalError


class Command(BaseCommand):
    help = '等待数据库可连接（docker-compose 启动时使用）'

    def handle(self, *args, **options):
        timeout = int(os.environ.get('DB_WAIT_SECONDS', '90'))
        started = time.time()
        while True:
            try:
                connections['default'].cursor()
                self.stdout.write(self.style.SUCCESS('数据库已就绪'))
                return
            except OperationalError:
                if time.time() - started >= timeout:
                    raise
                self.stdout.write('等待数据库连接...')
                time.sleep(2)
