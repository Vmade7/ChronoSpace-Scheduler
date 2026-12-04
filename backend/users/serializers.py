from rest_framework import serializers

from users.models import OrganizerGrant, PersonLedger, User


class UserSerializer(serializers.ModelSerializer):
    """用户信息（对外展示，不含密码）。"""
    avatar = serializers.SerializerMethodField()
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    is_organizer = serializers.BooleanField(read_only=True)
    is_teacher = serializers.BooleanField(read_only=True)
    ledger_identifier = serializers.CharField(source='ledger.identifier', read_only=True, default='')
    ledger_person_type = serializers.CharField(source='ledger.person_type', read_only=True, default='')
    organizer_grant_status = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'name', 'role', 'role_display', 'is_organizer', 'is_teacher',
            'phone', 'email', 'department', 'avatar', 'is_active', 'is_email_verified',
            'date_joined', 'created_at', 'ledger_identifier', 'ledger_person_type', 'organizer_grant_status',
        ]
        read_only_fields = ['id', 'date_joined', 'created_at', 'role']

    def get_organizer_grant_status(self, obj):
        grant = getattr(obj, 'organizer_grant', None)
        return grant.status if grant else ''

    def get_avatar(self, obj):
        """头像既可能是 MinIO 绝对 URL，也可能是本地/对象存储的相对路径。"""
        if not obj.avatar:
            return ''
        value = getattr(obj.avatar, 'name', None) or str(obj.avatar)
        if str(value).startswith(('http://', 'https://')):
            return str(value)
        try:
            return obj.avatar.url
        except ValueError:
            return str(value)


class PersonLedgerSerializer(serializers.ModelSerializer):
    person_type_display = serializers.CharField(source='get_person_type_display', read_only=True)

    class Meta:
        model = PersonLedger
        fields = '__all__'
        read_only_fields = ['imported_by', 'imported_at', 'updated_at']


class OrganizerGrantSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    user_name = serializers.CharField(source='user.name', read_only=True)

    class Meta:
        model = OrganizerGrant
        fields = '__all__'


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6, help_text='密码（至少6位）')
    password2 = serializers.CharField(write_only=True, help_text='确认密码')
    email = serializers.EmailField(required=True, help_text='用于接收激活链接')

    class Meta:
        model = User
        fields = ['username', 'password', 'password2', 'name', 'phone', 'email', 'department']

    def validate(self, attrs):
        if attrs.get('password') != attrs.get('password2'):
            raise serializers.ValidationError({'password2': '两次输入的密码不一致'})

        username = (attrs.get('username') or '').strip()
        name = (attrs.get('name') or '').strip()
        if not username or not name:
            raise serializers.ValidationError('学号/工号和姓名不能为空')

        ledger = PersonLedger.objects.filter(
            identifier=username, name=name, is_active=True,
        ).first()
        if ledger is None:
            raise serializers.ValidationError('学号/工号与姓名不在人员台账中，请联系管理员导入')
        if User.objects.filter(username=username).exists():
            raise serializers.ValidationError({'username': '该学号/工号已注册'})
        email = (attrs.get('email') or '').strip().lower()
        if not email:
            raise serializers.ValidationError({'email': '邮箱不能为空'})
        if User.objects.filter(email__iexact=email).exclude(email='').exists():
            raise serializers.ValidationError({'email': '该邮箱已被使用'})
        attrs['email'] = email

        attrs['ledger'] = ledger
        attrs['department'] = attrs.get('department') or ledger.department
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        ledger = validated_data.pop('ledger')
        user = User(
            role=ledger.person_type,
            ledger=ledger,
            is_email_verified=False,
            **validated_data,
        )
        user.set_password(password)
        user.save()
        return user


class ProfileSerializer(serializers.ModelSerializer):
    """个人中心：可修改个人信息与头像；角色/台账不允许自己改。

    avatar 接收上传接口返回的 URL 字符串，不要求再次上传文件。
    """
    avatar = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'name', 'phone', 'email', 'department', 'avatar']
        read_only_fields = ['id', 'username']


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=6)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    password = serializers.CharField(min_length=6)


class AdminResetPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(min_length=6)


class OrganizerGrantActionSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default='')
