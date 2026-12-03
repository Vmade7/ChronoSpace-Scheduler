from django.core.management.base import BaseCommand

from activities.services import auto_complete_due_activities


class Command(BaseCommand):
    help = '把已到结束时间的活动自动完结为“已结束”：进行中正常完成，已通过未确认使用的自动标记爽约；均归还设备、释放资源'

    def handle(self, *args, **options):
        completed = auto_complete_due_activities()
        self.stdout.write(self.style.SUCCESS(f'已自动完结 {completed} 个活动'))
