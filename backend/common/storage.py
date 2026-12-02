"""MinIO/S3 对象存储后端：docker-compose 中作为默认 media 存储。"""
import os

from storages.backends.s3boto3 import S3Boto3Storage


class MediaStorage(S3Boto3Storage):
    """头像、活动封面、通用上传文件统一写入 MinIO 的 media/ 前缀。"""

    location = os.environ.get('MINIO_MEDIA_PREFIX', 'media')
    default_acl = None
    file_overwrite = False
    querystring_auth = False
