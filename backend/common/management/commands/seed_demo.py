"""生成演示数据：活动、冲突。

用法：python manage.py seed_demo

依赖：先执行 python manage.py seed 初始化账号/场地/设备。
幂等：以状态历史中的“演示数据初始化”备注判重；旧“演示·”名称会自动清理。
"""
import os
import random
from datetime import timedelta, time as dtime

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from activities.conflicts import detect_conflicts, log_conflicts
from activities.models import Activity, ActivityStateHistory
from resources.models import Venue
from users.models import User

# 固定随机种子，保证多次执行结果一致
DEMO_NAME_PREFIX = ''
LEGACY_DEMO_PREFIX = '演示·'
DEMO_STATE_REMARK = '演示数据初始化'


class Command(BaseCommand):
    help = '生成演示用活动/冲突数据（幂等）'

    @transaction.atomic
    def handle(self, *args, **options):
        if not User.objects.filter(username='organizer').exists():
            self.stderr.write('请先执行 python manage.py seed 初始化基础数据')
            return
        # 旧的演示数据带“演示·”前缀；先清理为正常名称，再判断是否已生成
        legacy = list(Activity.objects.filter(name__startswith=LEGACY_DEMO_PREFIX))
        for activity in legacy:
            activity.name = activity.name[len(LEGACY_DEMO_PREFIX):]
            activity.save(update_fields=['name', 'updated_at'])
        if legacy:
            self.stdout.write(self.style.SUCCESS(f'已清理 {len(legacy)} 条演示数据名称前缀'))
        if legacy or ActivityStateHistory.objects.filter(remark=DEMO_STATE_REMARK).exists():
            self.stdout.write(self.style.WARNING('演示数据已存在，跳过（删除后重跑可重新生成）'))
            return

        rng = random.Random(20261130)
        admin_username = os.environ.get('ADMIN_USERNAME', 'admin')
        admin = User.objects.filter(username=admin_username).first()
        if admin is None:
            admin = User.objects.filter(role=User.ROLE_ADMIN).first()
        if admin is None:
            self.stderr.write('未找到管理员账号，请先设置 ADMIN_USERNAME 并执行 ensure_admin')
            return
        organizer = User.objects.get(username='organizer')
        venues = {v.code: v for v in Venue.objects.all()}
        today = timezone.now().date()

        # 便于写 9:00/14:30 这种时间
        def t(h, m=0):
            return dtime(h, m)

        now = timezone.now()

        # 按最终状态倒推完整状态链，让“状态流转记录/审批时长”可演示
        CHAINS = {
            Activity.STATUS_DRAFT: [('', 'DRAFT')],
            Activity.STATUS_PENDING: [('DRAFT', 'PENDING')],
            Activity.STATUS_APPROVED: [('DRAFT', 'PENDING'), ('PENDING', 'APPROVED')],
            Activity.STATUS_IN_PROGRESS: [('DRAFT', 'PENDING'), ('PENDING', 'APPROVED'), ('APPROVED', 'IN_PROGRESS')],
            Activity.STATUS_ENDED: [('DRAFT', 'PENDING'), ('PENDING', 'APPROVED'), ('APPROVED', 'IN_PROGRESS'), ('IN_PROGRESS', 'ENDED')],
            Activity.STATUS_REJECTED: [('DRAFT', 'PENDING'), ('PENDING', 'REJECTED')],
            Activity.STATUS_CANCELLED: [('DRAFT', 'CANCELLED')],
        }

        def add_history(act, from_status, to_status, at, remark=''):
            h = ActivityStateHistory.objects.create(
                activity=act, from_status=from_status, to_status=to_status,
                operator=act.organizer.username, remark=remark,
            )
            ActivityStateHistory.objects.filter(pk=h.pk).update(created_at=at, updated_at=at)
            return h

        def make(name, organizer_user, venue, date, start, end, status,
                 attendees=30, typ=Activity.TYPE_LECTURE, description='', credit=1.0):
            act = Activity.objects.create(
                name=name, type=typ, organizer=organizer_user, venue=venue,
                date=date, start_time=start, end_time=end, attendees=attendees,
                status=status, state_updated_at=now,
                contact_name=organizer_user.name or organizer_user.username,
                contact_phone=organizer_user.phone or '',
                credit_hours=credit, description=description,
            )
            chain = CHAINS.get(status, [('', status)])
            n = len(chain)
            for i, (fs, ts) in enumerate(chain):
                at = now - timedelta(hours=24 * (n - 1 - i))
                add_history(act, fs, ts, at, '演示数据初始化')
            return act

        self.stdout.write('正在生成演示活动…')

        v1 = venues['V001']  # 博学楼101 容60
        v2 = venues['V002']  # 博学楼201 容80
        v3 = venues['V003']  # 图书馆报告厅 容300
        v4 = venues['V004']  # 大学生活动中心 容120
        v5 = venues['V005']  # 田径场 容1000

        # ---------- 已通过（未来，用于活动广场/推荐） ----------
        approved_plans = [
            ('学术讲座：大模型与未来', Activity.TYPE_LECTURE, v3, today + timedelta(days=2), t(14), t(16), 200),
            ('校园歌手大赛', Activity.TYPE_ART, v3, today + timedelta(days=5), t(19), t(21, 30), 260),
            ('人工智能社团分享会', Activity.TYPE_CLUB, v1, today + timedelta(days=7), t(9), t(11), 50),
            ('新生篮球友谊赛', Activity.TYPE_SPORTS, v5, today + timedelta(days=8), t(15), t(17), 120),
            ('数据库设计竞赛答辩', Activity.TYPE_LECTURE, v2, today + timedelta(days=9), t(10), t(12), 70),
            ('文艺汇演排练', Activity.TYPE_ART, v4, today + timedelta(days=12), t(18), t(21), 100),
            ('网络安全讲座', Activity.TYPE_LECTURE, v3, today + timedelta(days=14), t(14), t(16), 180),
            ('志愿者服务培训', Activity.TYPE_MEETING, v2, today + timedelta(days=16), t(9), t(10, 30), 60),
            ('读书分享会', Activity.TYPE_CLUB, v1, today + timedelta(days=18), t(15), t(17), 40),
            ('毕业设计开题报告会', Activity.TYPE_MEETING, v2, today + timedelta(days=20), t(14), t(16), 75),
            ('校运动会开幕式彩排', Activity.TYPE_SPORTS, v5, today + timedelta(days=22), t(8), t(11), 500),
            ('科技创新创业路演', Activity.TYPE_MEETING, v4, today + timedelta(days=24), t(13), t(17), 110),
        ]
        for name, typ, venue, date, start, end, att in approved_plans:
            make(DEMO_NAME_PREFIX + name, organizer, venue, date, start, end,
                 Activity.STATUS_APPROVED, attendees=att, typ=typ,
                 description=f'# {name}\n\n活动已通过审批。', credit=1.0)

        # ---------- 进行中（今天） ----------
        in_progress = [
            ('程序设计实训答疑', Activity.TYPE_LECTURE, v1, today, t(8), t(10), 45),
            ('社团招新宣讲', Activity.TYPE_CLUB, v4, today, t(14), t(16), 90),
        ]
        for name, typ, venue, date, start, end, att in in_progress:
            make(DEMO_NAME_PREFIX + name, organizer, venue, date, start, end,
                 Activity.STATUS_IN_PROGRESS, attendees=att, typ=typ,
                 description=f'# {name}\n\n活动正在进行。', credit=1.0)

        # ---------- 已结束（过去，历史数据） ----------
        ended_plans = [
            ('校运会：田径项目', Activity.TYPE_SPORTS, v5, today - timedelta(days=3), t(8), t(12), 800),
            ('英语角：口语练习', Activity.TYPE_CLUB, v1, today - timedelta(days=5), t(19), t(20, 30), 35),
            ('机器学习导论讲座', Activity.TYPE_LECTURE, v3, today - timedelta(days=8), t(14), t(16), 240),
            ('迎新晚会', Activity.TYPE_ART, v3, today - timedelta(days=12), t(19), t(21), 300),
            ('宿舍文化节评选', Activity.TYPE_MEETING, v2, today - timedelta(days=15), t(15), t(17), 60),
            ('足球院系对抗赛', Activity.TYPE_SPORTS, v5, today - timedelta(days=20), t(14), t(16), 160),
            ('考研经验交流会', Activity.TYPE_LECTURE, v2, today - timedelta(days=25), t(19), t(21), 80),
        ]
        for name, typ, venue, date, start, end, att in ended_plans:
            make(DEMO_NAME_PREFIX + name, organizer, venue, date, start, end,
                 Activity.STATUS_ENDED, attendees=att, typ=typ,
                 description=f'# {name}\n\n活动已结束。', credit=1.0)

        # ---------- 待审批（未来，用于审批演示；含刻意制造的冲突） ----------
        # 1. 与已通过“学术讲座：大模型与未来”同场地时间重叠 → VENUE_OVERLAP ERROR
        make(DEMO_NAME_PREFIX + '社团迎新会', organizer, v3,
             today + timedelta(days=2), t(15), t(17),
             Activity.STATUS_PENDING, attendees=180, typ=Activity.TYPE_CLUB,
             description='与同日“大模型讲座”场地时间重叠。')
        # 2. 人数超容量 → CAPACITY_EXCEEDED ERROR
        make(DEMO_NAME_PREFIX + '大型招聘会', organizer, v1,
             today + timedelta(days=4), t(14), t(16),
             Activity.STATUS_PENDING, attendees=200, typ=Activity.TYPE_MEETING,
             description='人数超过图书馆容量。')
        # 3. 两条待审批活动互相重叠 → VENUE_OVERLAP WARNING
        make(DEMO_NAME_PREFIX + '班级团建', organizer, v1,
             today + timedelta(days=6), t(9), t(11),
             Activity.STATUS_PENDING, attendees=40, typ=Activity.TYPE_OTHER,
             description='与同日“主题班会”时间重叠（同为待审批，警告级）。')
        make(DEMO_NAME_PREFIX + '主题班会', admin, v1,
             today + timedelta(days=6), t(10), t(12),
             Activity.STATUS_PENDING, attendees=40, typ=Activity.TYPE_MEETING,
             description='与同日“班级团建”时间重叠（同为待审批，警告级）。')
        # 4. 组织者自身同时段已有已通过活动 → ORGANIZER_OVERLAP ERROR
        make(DEMO_NAME_PREFIX + '科研组会', organizer, v2,
             today + timedelta(days=7), t(9), t(11),
             Activity.STATUS_PENDING, attendees=30, typ=Activity.TYPE_MEETING,
             description='组织者与同日“社团分享会”时段冲突。')

        # ---------- 草稿 / 已驳回 / 已取消 ----------
        make(DEMO_NAME_PREFIX + '待完善的技术沙龙', organizer, v2,
             today + timedelta(days=10), t(14), t(16),
             Activity.STATUS_DRAFT, attendees=50, typ=Activity.TYPE_LECTURE)
        make(DEMO_NAME_PREFIX + '待完善的外出实践', admin, v4,
             today + timedelta(days=11), t(9), t(12),
             Activity.STATUS_DRAFT, attendees=80, typ=Activity.TYPE_OTHER)
        make(DEMO_NAME_PREFIX + '被驳回的联谊活动', organizer, v1,
             today + timedelta(days=3), t(9), t(10, 30),
             Activity.STATUS_REJECTED, attendees=30, typ=Activity.TYPE_CLUB)
        make(DEMO_NAME_PREFIX + '被驳回的宣讲会', admin, v2,
             today + timedelta(days=5), t(14), t(15),
             Activity.STATUS_REJECTED, attendees=40, typ=Activity.TYPE_MEETING)
        make(DEMO_NAME_PREFIX + '因故取消的观影活动', organizer, v4,
             today + timedelta(days=4), t(19), t(21),
             Activity.STATUS_CANCELLED, attendees=100, typ=Activity.TYPE_ART)

        self.stdout.write(self.style.SUCCESS('演示活动已生成'))

        # ---------- 冲突日志 ----------
        # 对“待审批”活动跑类型化冲突检测并写日志，供审批/裁决界面演示
        conflict_logs = 0
        for act in Activity.objects.filter(status=Activity.STATUS_PENDING):
            details = detect_conflicts(act)
            logs = log_conflicts(act, details, resolved_by='系统')
            conflict_logs += len(logs)
        self.stdout.write(self.style.SUCCESS(f'已生成 {conflict_logs} 条冲突日志'))

        self.stdout.write(self.style.SUCCESS('演示数据初始化完成！'))
