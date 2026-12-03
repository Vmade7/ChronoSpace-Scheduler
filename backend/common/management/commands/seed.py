"""初始化数据：创建管理员账号 + 示例场地/设备。

用法：python manage.py seed
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction

from users.models import OrganizerGrant, PersonLedger, User
from users.services import ensure_admin_account
from resources.models import Venue, Equipment, BundleTemplate, BundleTemplateItem


class Command(BaseCommand):
    help = '初始化管理员账号与示例数据'

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. 管理员账号：从 ADMIN_USERNAME/ADMIN_PASSWORD 环境变量读取
        admin, created = ensure_admin_account()
        if created:
            self.stdout.write(self.style.SUCCESS(f'已创建管理员 {admin.username}'))
        else:
            self.stdout.write(self.style.SUCCESS(f'已同步管理员 {admin.username} 的账号信息'))

        # 2. 人员台账 + 学生/教师示例账号
        ledger_student, _ = PersonLedger.objects.update_or_create(
            identifier='student',
            defaults={'name': '张三', 'person_type': PersonLedger.PERSON_STUDENT,
                      'department': '计算机学院', 'is_active': True},
        )
        ledger_teacher, _ = PersonLedger.objects.update_or_create(
            identifier='teacher',
            defaults={'name': '李老师', 'person_type': PersonLedger.PERSON_TEACHER,
                      'department': '计算机学院', 'is_active': True},
        )
        student, created = User.objects.get_or_create(
            username='student',
            defaults={'role': User.ROLE_STUDENT, 'name': '张三',
                      'department': '计算机学院', 'phone': '13800000000'},
        )
        student.role = User.ROLE_STUDENT
        student.ledger = ledger_student
        student.save(update_fields=['role', 'ledger', 'updated_at'])
        if created:
            student.set_password('student123')
            student.save(update_fields=['password'])
            self.stdout.write(self.style.SUCCESS('已创建学生 student / student123'))
        teacher, created = User.objects.get_or_create(
            username='teacher',
            defaults={'role': User.ROLE_TEACHER, 'name': '李老师',
                      'department': '计算机学院', 'phone': '13800000001'},
        )
        teacher.role = User.ROLE_TEACHER
        teacher.ledger = ledger_teacher
        teacher.save(update_fields=['role', 'ledger', 'updated_at'])
        if created:
            teacher.set_password('teacher123')
            teacher.save(update_fields=['password'])
            self.stdout.write(self.style.SUCCESS('已创建教师 teacher / teacher123（默认未授权组织）'))

        # 3. 示例场地
        venues = [
            # 名称对应常州工学院校园地图中的主要地点
            ('图书馆', 'V001', Venue.TYPE_AUDITORIUM, 300, '图书馆', True, True, True, True),
            ('文化艺术中心', 'V002', Venue.TYPE_AUDITORIUM, 500, '文化艺术中心', True, True, True, True),
            ('体育馆', 'V003', Venue.TYPE_PLAYGROUND, 800, '体育馆', True, True, True, True),
            ('体育场', 'V004', Venue.TYPE_PLAYGROUND, 2000, '体育场', False, True, False, False),
            ('产教楼AB', 'V005', Venue.TYPE_CLASSROOM, 120, '产教楼AB', True, True, True, True),
            ('产教楼CDE', 'V006', Venue.TYPE_CLASSROOM, 120, '产教楼CDE', True, True, True, True),
            ('行政楼', 'V007', Venue.TYPE_MEETING_ROOM, 100, '行政楼', True, True, True, True),
            ('天枢楼', 'V008', Venue.TYPE_CLASSROOM, 100, '天枢楼', True, True, True, True),
            ('开阳楼', 'V009', Venue.TYPE_CLASSROOM, 120, '开阳楼', True, True, True, True),
            ('天璇楼', 'V010', Venue.TYPE_CLASSROOM, 100, '天璇楼', True, True, True, True),
            ('天玑楼', 'V011', Venue.TYPE_CLASSROOM, 100, '天玑楼', True, True, True, True),
            ('天权楼', 'V012', Venue.TYPE_CLASSROOM, 100, '天权楼', True, True, True, True),
            ('玉衡楼', 'V013', Venue.TYPE_CLASSROOM, 100, '玉衡楼', True, True, True, True),
        ]
        for name, code, vtype, cap, loc, hp, hs, ha, hm in venues:
            venue, created = Venue.objects.get_or_create(
                code=code,
                defaults=dict(name=name, type=vtype, capacity=cap, location=loc,
                              has_projector=hp, has_sound=hs, has_ac=ha, has_microphone=hm),
            )
            if not created:
                # 旧库中已有 V001-V005，重新执行 seed 时同步为新地图名称
                venue.name = name
                venue.type = vtype
                venue.capacity = cap
                venue.location = loc
                venue.has_projector = hp
                venue.has_sound = hs
                venue.has_ac = ha
                venue.has_microphone = hm
                venue.save(update_fields=['name', 'type', 'capacity', 'location',
                                          'has_projector', 'has_sound', 'has_ac', 'has_microphone',
                                          'updated_at'])
        self.stdout.write(self.style.SUCCESS('示例场地已就绪'))

        # 4. 示例设备
        equipments = [
            ('便携投影仪', 'E001', Equipment.TYPE_PROJECTOR, 10, 10, '设备库房A'),
            ('音响系统', 'E002', Equipment.TYPE_SOUND_SYSTEM, 8, 8, '设备库房A'),
            ('无线麦克风', 'E003', Equipment.TYPE_MICROPHONE, 20, 20, '设备库房B'),
            ('笔记本电脑', 'E004', Equipment.TYPE_COMPUTER, 15, 15, '设备库房B'),
            ('投影幕布', 'E005', Equipment.TYPE_OTHER, 6, 6, '设备库房A'),
            ('激光翻页笔', 'E006', Equipment.TYPE_OTHER, 12, 12, '设备库房B'),
            ('会议摄像头', 'E007', Equipment.TYPE_OTHER, 5, 5, '设备库房A'),
            ('全向麦克风', 'E008', Equipment.TYPE_MICROPHONE, 6, 6, '设备库房B'),
            ('领夹麦克风', 'E009', Equipment.TYPE_MICROPHONE, 12, 12, '设备库房B'),
            ('视频会议终端', 'E010', Equipment.TYPE_OTHER, 3, 3, '设备库房A'),
            ('电子白板', 'E011', Equipment.TYPE_OTHER, 4, 4, '设备库房A'),
            ('调音台', 'E012', Equipment.TYPE_SOUND_SYSTEM, 3, 3, '设备库房A'),
            ('HDMI 切换器', 'E013', Equipment.TYPE_OTHER, 8, 8, '设备库房B'),
            ('USB-C 扩展坞', 'E014', Equipment.TYPE_OTHER, 10, 10, '设备库房B'),
        ]
        for name, code, etype, total, avail, loc in equipments:
            Equipment.objects.get_or_create(
                code=code,
                defaults=dict(name=name, type=etype, total_count=total,
                              available_count=avail, location=loc),
            )
        self.stdout.write(self.style.SUCCESS('示例设备已就绪'))

        # 4.1 多设备捆绑模板（会议 / 讲座场景）
        equipment_by_code = {e.code: e for e in Equipment.objects.all()}
        template_specs = [
            ('会议标准模板', Venue.TYPE_MEETING_ROOM, [
                ('E001', 1, True), ('E003', 2, True), ('E007', 1, False),
                ('E006', 1, False),
            ]),
            ('讲座标准模板', Venue.TYPE_AUDITORIUM, [
                ('E001', 1, True), ('E002', 1, True), ('E003', 2, True),
                ('E009', 1, False),
            ]),
        ]
        for tpl_name, venue_type, rows in template_specs:
            template, _ = BundleTemplate.objects.get_or_create(
                name=tpl_name,
                defaults={'venue_type': venue_type, 'item_type': BundleTemplate.ITEM_TYPE_EQUIPMENT},
            )
            if not template.items.exists():
                for code, quantity, required in rows:
                    equipment = equipment_by_code.get(code)
                    if equipment:
                        BundleTemplateItem.objects.create(
                            template=template, equipment=equipment,
                            quantity=quantity, is_required=required,
                        )
        self.stdout.write(self.style.SUCCESS('示例捆绑模板已就绪'))

        # 5. 演示一个“已授权组织者”账号：organizer / organizer123
        ledger_org, _ = PersonLedger.objects.update_or_create(
            identifier='organizer',
            defaults={'name': '王组织', 'person_type': PersonLedger.PERSON_STUDENT,
                      'department': '计算机学院', 'is_active': True},
        )
        org, created = User.objects.get_or_create(
            username='organizer',
            defaults={'role': User.ROLE_STUDENT, 'name': '王组织',
                      'department': '计算机学院', 'phone': '13800000002'},
        )
        org.role = User.ROLE_STUDENT
        org.ledger = ledger_org
        org.save(update_fields=['role', 'ledger', 'updated_at'])
        if created:
            org.set_password('organizer123')
            org.save(update_fields=['password'])
        OrganizerGrant.objects.update_or_create(
            user=org,
            defaults={'status': OrganizerGrant.STATUS_APPROVED,
                      'granted_by': admin, 'granted_at': timezone.now(),
                      'reason': '演示账号：已授权组织者'},
        )
        self.stdout.write(self.style.SUCCESS('已创建已授权组织者 organizer / organizer123'))

        self.stdout.write(self.style.SUCCESS('初始化完成！'))
