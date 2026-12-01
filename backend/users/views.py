import csv
import io

from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from activities.models import Activity
from audit.services import log as audit_log
from common.permissions import IsAdminUser
from notifications.models import Notification, notify
from users.models import OrganizerGrant, PersonLedger, User
from users.serializers import (
    UserSerializer, PersonLedgerSerializer, RegisterSerializer, ProfileSerializer,
    ChangePasswordSerializer, ResetPasswordSerializer, AdminResetPasswordSerializer,
    OrganizerGrantActionSerializer,
)


def _issue_token(user):
    """为用户签发 JWT（access + refresh），并附带用户信息。"""
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserSerializer(user).data,
    }


class RegisterView(APIView):
    """注册：POST /api/users/register/"""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({'user': UserSerializer(user).data}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """登录：POST /api/users/login/  -> 返回 JWT（加分项：JWT 无状态登录）"""
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        username = request.data.get('username', '')
        password = request.data.get('password', '')
        user = User.objects.filter(username=username).first()
        if user is None or not user.check_password(password):
            return Response({'detail': '用户名或密码错误'}, status=status.HTTP_400_BAD_REQUEST)
        if not user.is_active:
            return Response({'detail': '账号已被禁用'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(_issue_token(user))


class LogoutView(APIView):
    """退出：JWT 无状态，服务端无需销毁会话，客户端删除本地 token 即可。"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        return Response({'message': '退出成功'})


class ChangePasswordView(APIView):
    """修改密码：POST /api/users/change-password/"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response({'detail': '原密码错误'}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return Response({'message': '密码修改成功'})


class ResetPasswordView(APIView):
    """找回密码：POST /api/users/reset-password/

    简化流程：用 用户名 + 注册手机号 做身份校验，通过后重置密码。
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = User.objects.filter(username=data['username'], phone=data['phone']).first()
        if user is None:
            return Response({'detail': '用户名与手机号不匹配'}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(data['new_password'])
        user.save()
        return Response({'message': '密码重置成功，请使用新密码登录'})


class ProfileView(APIView):
    """个人中心：GET/PUT /api/users/profile/"""
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def put(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)


class UserViewSet(viewsets.ModelViewSet):
    """管理员用户管理：/api/users/manage/"""
    queryset = User.objects.select_related('ledger', 'organizer_grant').all().order_by('-date_joined')
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    filterset_fields = ['role', 'is_active']
    search_fields = ['username', 'name', 'phone', 'department']
    ordering_fields = ['date_joined', 'username']

    def create(self, request, *args, **kwargs):
        return Response({'detail': '用户只能通过人员台账注册，不能在此直接创建'}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def destroy(self, request, *args, **kwargs):
        return Response({'detail': '用户不允许删除，请使用禁用'}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    @action(detail=True, methods=['post'])
    def grant_organizer(self, request, pk=None):
        """授予组织活动权限：管理员唯一授权源。"""
        user = self.get_object()
        serializer = OrganizerGrantActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data.get('reason', '')
        grant, _ = OrganizerGrant.objects.update_or_create(
            user=user,
            defaults={
                'status': OrganizerGrant.STATUS_APPROVED,
                'granted_by': request.user,
                'granted_at': timezone.now(),
                'revoked_at': None,
                'reason': reason,
            },
        )
        user.refresh_from_db()
        audit_log(
            operator=request.user.username, operation='UPDATE', target_type='USER',
            target_id=user.id, after={'organizer': 'APPROVED', 'reason': reason}, request=request,
        )
        notify(
            user, Notification.TYPE_AUTHORIZATION, '已授予组织活动权限',
            f'管理员已授予你组织活动权限' + (f'：{reason}' if reason else ''),
        )
        return Response(UserSerializer(user).data)

    @action(detail=True, methods=['post'])
    def revoke_organizer(self, request, pk=None):
        """撤销组织权限：锁定其草稿，已通过/进行中活动继续走流程。"""
        user = self.get_object()
        serializer = OrganizerGrantActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reason = serializer.validated_data.get('reason', '')
        grant, _ = OrganizerGrant.objects.update_or_create(
            user=user,
            defaults={
                'status': OrganizerGrant.STATUS_REVOKED,
                'granted_by': request.user,
                'revoked_at': timezone.now(),
                'reason': reason,
            },
        )
        user.refresh_from_db()
        locked = Activity.objects.filter(
            organizer=user, status=Activity.STATUS_DRAFT,
        ).update(is_locked=True, locked_reason='组织者权限被撤销，等待管理员接管')
        audit_log(
            operator=request.user.username, operation='UPDATE', target_type='USER',
            target_id=user.id, after={'organizer': 'REVOKED', 'reason': reason, 'locked_drafts': locked},
            request=request,
        )
        notify(
            user, Notification.TYPE_AUTHORIZATION, '组织活动权限已被撤销',
            f'管理员已撤销你的组织活动权限' + (f'：{reason}' if reason else ''),
        )
        return Response({'message': f'已撤销组织权限，锁定 {locked} 个草稿', 'user': UserSerializer(user).data})

    @action(detail=True, methods=['post'])
    def assign_role(self, request, pk=None):
        """身份由人员台账决定，管理员不能直接用角色接口提权。"""
        return Response(
            {'detail': '身份由人员台账决定；如需调整，请更新台账或使用组织权限授权'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    @action(detail=True, methods=['post'])
    def reset_password(self, request, pk=None):
        """管理员重置用户密码。"""
        user = self.get_object()
        serializer = AdminResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return Response({'message': '密码已重置'})

    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """启用/禁用账号。"""
        user = self.get_object()
        user.is_active = not user.is_active
        user.save()
        return Response(UserSerializer(user).data)


class LedgerViewSet(viewsets.ReadOnlyModelViewSet):
    """人员台账查询：/api/users/ledger/（管理员）"""
    queryset = PersonLedger.objects.all().order_by('identifier')
    serializer_class = PersonLedgerSerializer
    permission_classes = [IsAdminUser]
    filterset_fields = ['person_type', 'is_active', 'department']
    search_fields = ['identifier', 'name', 'department']
    ordering_fields = ['identifier', 'imported_at']


class LedgerImportView(APIView):
    """人员台账导入：POST /api/users/ledger/import/（CSV/XLSX，管理员）"""
    permission_classes = [IsAdminUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded = request.FILES.get('file')
        if not uploaded:
            return Response({'detail': '请选择文件'}, status=status.HTTP_400_BAD_REQUEST)

        filename = uploaded.name.lower()
        try:
            if filename.endswith('.csv'):
                rows = list(csv.DictReader(io.TextIOWrapper(uploaded.file, encoding='utf-8-sig')))
            elif filename.endswith('.xlsx'):
                from openpyxl import load_workbook
                sheet = load_workbook(uploaded, read_only=True, data_only=True).active
                values = list(sheet.values)
                if not values:
                    return Response({'detail': '文件为空'}, status=status.HTTP_400_BAD_REQUEST)
                header = [str(x).strip() for x in values[0]]
                rows = [dict(zip(header, row)) for row in values[1:]]
            else:
                return Response({'detail': '仅支持 CSV/XLSX'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response({'detail': f'文件解析失败：{exc}'}, status=status.HTTP_400_BAD_REQUEST)

        created, updated, errors = 0, 0, []
        with transaction.atomic():
            for index, row in enumerate(rows, start=2):
                identifier = str(row.get('identifier') or row.get('学号/工号') or '').strip()
                name = str(row.get('name') or row.get('姓名') or '').strip()
                person_type = str(row.get('person_type') or row.get('身份类型') or '').strip().upper()
                department = str(row.get('department') or row.get('学院/部门') or '').strip()
                if not identifier or not name:
                    errors.append(f'第 {index} 行：学号/工号和姓名不能为空')
                    continue
                if person_type not in (PersonLedger.PERSON_STUDENT, PersonLedger.PERSON_TEACHER):
                    errors.append(f'第 {index} 行：身份类型必须是 STUDENT 或 TEACHER')
                    continue
                _, is_created = PersonLedger.objects.update_or_create(
                    identifier=identifier,
                    defaults={
                        'name': name,
                        'person_type': person_type,
                        'department': department,
                        'is_active': True,
                        'imported_by': request.user,
                    },
                )
                if is_created:
                    created += 1
                else:
                    updated += 1

        audit_log(
            operator=request.user.username, operation='UPDATE', target_type='USER',
            target_id=None, after={'ledger_imported': created + updated, 'errors': len(errors)},
            request=request,
        )
        return Response({
            'created': created,
            'updated': updated,
            'errors': errors,
            'message': f'导入完成：新增 {created}，更新 {updated}，错误 {len(errors)}',
        })
