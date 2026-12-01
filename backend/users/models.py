import hashlib
import secrets

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class PersonLedger(models.Model):
    """人员台账：学生/教师的准入白名单。

    管理员通过 CSV/XLSX 导入；注册时用“学号/工号 + 姓名”匹配，
    匹配成功后从 person_type 继承 User.role。
    管理员账号不进入台账，由 seed/命令行创建。
    """
    PERSON_STUDENT = 'STUDENT'
    PERSON_TEACHER = 'TEACHER'
    PERSON_TYPE_CHOICES = (
        (PERSON_STUDENT, '学生'),
        (PERSON_TEACHER, '教师'),
    )

    identifier = models.CharField('学号/工号', max_length=50, unique=True)
    name = models.CharField('姓名', max_length=50)
    person_type = models.CharField('身份类型', max_length=20, choices=PERSON_TYPE_CHOICES, default=PERSON_STUDENT)
    department = models.CharField('学院/部门', max_length=100, blank=True, default='')
    is_active = models.BooleanField('是否有效', default=True)
    imported_by = models.ForeignKey('users.User', null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name='imported_ledgers')
    imported_at = models.DateTimeField('导入时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'person_ledger'
        verbose_name = '人员台账'
        verbose_name_plural = verbose_name
        ordering = ['identifier']

    def __str__(self):
        return f'{self.identifier} {self.name}（{self.get_person_type_display()}）'


class User(AbstractUser):
    """用户模型：身份（学生/教师/管理员）与组织授权（is_organizer）正交。"""
    ROLE_STUDENT = 'STUDENT'
    ROLE_TEACHER = 'TEACHER'
    ROLE_ADMIN = 'ADMIN'
    # 兼容旧代码/旧数据：原来的 USER 现在就是 STUDENT
    ROLE_USER = ROLE_STUDENT
    ROLE_CHOICES = (
        (ROLE_STUDENT, '学生'),
        (ROLE_TEACHER, '教师'),
        (ROLE_ADMIN, '管理员'),
    )

    role = models.CharField('身份', max_length=20, choices=ROLE_CHOICES, default=ROLE_STUDENT)
    name = models.CharField('真实姓名', max_length=50, default='')
    phone = models.CharField('电话', max_length=20, blank=True, default='')
    department = models.CharField('部门/学院', max_length=100, blank=True, default='')
    avatar = models.ImageField('头像', upload_to='avatars/', null=True, blank=True)
    ledger = models.OneToOneField(PersonLedger, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name='user', verbose_name='人员台账')
    is_email_verified = models.BooleanField('邮箱是否已验证', default=True)
    email_verified_at = models.DateTimeField('邮箱验证时间', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = verbose_name

    @property
    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def is_teacher(self):
        return self.role == self.ROLE_TEACHER

    @property
    def is_organizer(self):
        """管理员天然可组织；学生/教师需要有效的 OrganizerGrant。"""
        if self.role == self.ROLE_ADMIN:
            return True
        try:
            return self.organizer_grant.status == OrganizerGrant.STATUS_APPROVED
        except OrganizerGrant.DoesNotExist:
            return False

    def __str__(self):
        return f'{self.username}({self.name})'


class OrganizerGrant(models.Model):
    """组织活动授权：管理员是唯一授权源，授予/撤销全程留痕。"""
    STATUS_PENDING = 'PENDING'
    STATUS_APPROVED = 'APPROVED'
    STATUS_REVOKED = 'REVOKED'
    STATUS_CHOICES = (
        (STATUS_PENDING, '待审批'),
        (STATUS_APPROVED, '已授予'),
        (STATUS_REVOKED, '已撤销'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='organizer_grant')
    status = models.CharField('授权状态', max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    granted_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name='granted_organizers')
    granted_at = models.DateTimeField('授予时间', null=True, blank=True)
    revoked_at = models.DateTimeField('撤销时间', null=True, blank=True)
    reason = models.TextField('授权/撤销原因', blank=True, default='')
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 'organizer_grants'
        verbose_name = '组织活动授权'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.user.username}: {self.get_status_display()}'


class EmailToken(models.Model):
    """邮箱验证/重置密码的一次性 Token：只存哈希，限时、一次消费。"""
    TYPE_ACTIVATION = 'activation'
    TYPE_PASSWORD_RESET = 'password_reset'
    TYPE_CHOICES = (
        (TYPE_ACTIVATION, '邮箱激活'),
        (TYPE_PASSWORD_RESET, '重置密码'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_tokens')
    token_hash = models.CharField('Token 哈希', max_length=64, unique=True)
    token_type = models.CharField('类型', max_length=20, choices=TYPE_CHOICES)
    expires_at = models.DateTimeField('过期时间')
    used_at = models.DateTimeField('使用时间', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 'email_tokens'
        verbose_name = '邮箱 Token'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']

    @classmethod
    def issue(cls, user, token_type, minutes=30):
        # 同一用户同类型旧 Token 立即作废
        cls.objects.filter(user=user, token_type=token_type, used_at__isnull=True).update(used_at=timezone.now())
        raw = secrets.token_urlsafe(32)
        cls.objects.create(
            user=user,
            token_hash=hashlib.sha256(raw.encode()).hexdigest(),
            token_type=token_type,
            expires_at=timezone.now() + timezone.timedelta(minutes=minutes),
        )
        return raw

    def consume(self, raw):
        valid = (
            self.used_at is None
            and self.expires_at > timezone.now()
            and secrets.compare_digest(self.token_hash, hashlib.sha256(raw.encode()).hexdigest())
        )
        if valid:
            self.used_at = timezone.now()
            self.save(update_fields=['used_at'])
        return valid

    def __str__(self):
        return f'{self.user.username}: {self.token_type}'
