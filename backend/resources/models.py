from django.db import models

from common.models import BaseModel


class Venue(BaseModel):
    """场地表：与原 Java 系统 venues 表 1:1 对应。"""
    TYPE_CLASSROOM = 'CLASSROOM'
    TYPE_AUDITORIUM = 'AUDITORIUM'
    TYPE_PLAYGROUND = 'PLAYGROUND'
    TYPE_MEETING_ROOM = 'MEETING_ROOM'
    TYPE_CHOICES = (
        (TYPE_CLASSROOM, '教室'),
        (TYPE_AUDITORIUM, '报告厅/礼堂'),
        (TYPE_PLAYGROUND, '操场/户外'),
        (TYPE_MEETING_ROOM, '会议室'),
    )

    STATUS_AVAILABLE = 'AVAILABLE'
    STATUS_MAINTENANCE = 'MAINTENANCE'
    STATUS_OCCUPIED = 'OCCUPIED'
    STATUS_CHOICES = (
        (STATUS_AVAILABLE, '可用'),
        (STATUS_MAINTENANCE, '维护中'),
        (STATUS_OCCUPIED, '已占用'),
    )

    name = models.CharField('场地名称', max_length=100)
    code = models.CharField('场地编号', max_length=50, unique=True, null=True, blank=True)
    type = models.CharField('场地类型', max_length=50, choices=TYPE_CHOICES, default=TYPE_CLASSROOM)
    capacity = models.IntegerField('容纳人数', default=0)
    location = models.CharField('位置描述', max_length=200, blank=True, default='')
    has_projector = models.BooleanField('投影仪', default=False)
    has_sound = models.BooleanField('音响', default=False)
    has_ac = models.BooleanField('空调', default=False)
    has_microphone = models.BooleanField('麦克风', default=False)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_AVAILABLE)
    status_updated_at = models.DateTimeField('状态更新时间', null=True, blank=True)
    maintenance_reason = models.TextField('维护原因', blank=True, default='')

    class Meta:
        db_table = 'venues'
        verbose_name = '场地'
        verbose_name_plural = verbose_name

    @property
    def equipment_score(self):
        """设备齐全度：0.0 ~ 1.0（智能推荐引擎使用）。"""
        total = sum([self.has_projector, self.has_sound, self.has_ac, self.has_microphone])
        return total / 4.0

    def __str__(self):
        return self.name


class Equipment(BaseModel):
    """设备表。"""
    TYPE_PROJECTOR = 'PROJECTOR'
    TYPE_SOUND_SYSTEM = 'SOUND_SYSTEM'
    TYPE_MICROPHONE = 'MICROPHONE'
    TYPE_COMPUTER = 'COMPUTER'
    TYPE_OTHER = 'OTHER'
    TYPE_CHOICES = (
        (TYPE_PROJECTOR, '投影仪'),
        (TYPE_SOUND_SYSTEM, '音响系统'),
        (TYPE_MICROPHONE, '麦克风'),
        (TYPE_COMPUTER, '电脑'),
        (TYPE_OTHER, '其他'),
    )

    STATUS_AVAILABLE = 'AVAILABLE'
    STATUS_MAINTENANCE = 'MAINTENANCE'
    STATUS_LOST = 'LOST'
    STATUS_CHOICES = (
        (STATUS_AVAILABLE, '可用'),
        (STATUS_MAINTENANCE, '维护中'),
        (STATUS_LOST, '丢失'),
    )

    name = models.CharField('设备名称', max_length=100)
    code = models.CharField('设备编号', max_length=50, unique=True, null=True, blank=True)
    type = models.CharField('设备类型', max_length=50, choices=TYPE_CHOICES, default=TYPE_OTHER)
    total_count = models.IntegerField('总数量', default=0)
    available_count = models.IntegerField('可用数量', default=0)
    location = models.CharField('存放位置', max_length=200, blank=True, default='')
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_AVAILABLE)

    class Meta:
        db_table = 'equipment'
        verbose_name = '设备'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class BundleTemplate(BaseModel):
    """捆绑模板：一键预约场地及其配套设备。"""
    ITEM_TYPE_EQUIPMENT = 'EQUIPMENT'
    ITEM_TYPE_CHOICES = ((ITEM_TYPE_EQUIPMENT, '设备'),)

    name = models.CharField('模板名称', max_length=100)
    venue_type = models.CharField('适用场地类型', max_length=50, blank=True, default='')
    item_type = models.CharField('捆绑项类型', max_length=20, choices=ITEM_TYPE_CHOICES, default=ITEM_TYPE_EQUIPMENT)

    class Meta:
        db_table = 'bundle_templates'
        verbose_name = '捆绑模板'
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class BundleTemplateItem(BaseModel):
    """捆绑模板中的设备明细：一个模板可以包含多台设备。"""
    template = models.ForeignKey(BundleTemplate, on_delete=models.CASCADE, related_name='items')
    equipment = models.ForeignKey(Equipment, on_delete=models.CASCADE, related_name='bundle_template_items')
    quantity = models.IntegerField('默认数量', default=1)
    is_required = models.BooleanField('是否必选', default=False)

    class Meta:
        db_table = 'bundle_template_items'
        verbose_name = '模板设备明细'
        verbose_name_plural = verbose_name
        constraints = [
            models.UniqueConstraint(fields=['template', 'equipment'], name='uniq_template_equipment'),
        ]

    def __str__(self):
        return f'{self.template.name} - {self.equipment.name} x{self.quantity}'

