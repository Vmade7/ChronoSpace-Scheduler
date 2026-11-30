"""公共基础设施视图：健康检查 + 文件/图片上传。"""
import os
import uuid

from django.conf import settings
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

# 允许上传的文件扩展名与大小上限（2MB 图片 / 10MB 附件）
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'}
MAX_IMAGE_SIZE = 2 * 1024 * 1024
MAX_FILE_SIZE = 10 * 1024 * 1024


class HealthView(APIView):
    permission_classes = []
    authentication_classes = []

    def get(self, request):
        return Response({'status': 'ok', 'service': 'campus-scheduler'})


class UploadView(APIView):
    """通用文件/图片上传接口（加分项：文件/图片上传）。

    POST /api/common/upload/  (multipart/form-data, field=file)
    """
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'detail': '未选择文件'}, status=400)

        ext = os.path.splitext(file.name)[1].lower()
        is_image = file.content_type and file.content_type.startswith('image')

        if is_image:
            if ext not in IMAGE_EXTS:
                return Response({'detail': '不支持的图片格式'}, status=400)
            if file.size > MAX_IMAGE_SIZE:
                return Response({'detail': '图片大小不能超过 2MB'}, status=400)
            sub = 'images'
        else:
            if file.size > MAX_FILE_SIZE:
                return Response({'detail': '文件大小不能超过 10MB'}, status=400)
            sub = 'files'

        rel = f'uploads/{sub}/{uuid.uuid4().hex}{ext}'
        abs_path = settings.MEDIA_ROOT / rel
        abs_path.parent.mkdir(parents=True, exist_ok=True)

        with open(abs_path, 'wb+') as destination:
            for chunk in file.chunks():
                destination.write(chunk)

        url = settings.MEDIA_URL + rel
        return Response({
            'url': url,
            'name': file.name,
            'size': file.size,
            'content_type': file.content_type,
        })
