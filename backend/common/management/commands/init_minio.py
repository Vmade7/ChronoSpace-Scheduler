"""在 MinIO 就绪后创建 bucket 并设置匿名只读，替代容易拉取失败的 minio/mc 初始化容器。"""
import json
import time

import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = '创建 MinIO bucket 并设置公共读（仅在 USE_MINIO=1 时由入口脚本执行）'

    def handle(self, *args, **options):
        if not settings.USE_MINIO:
            self.stdout.write('USE_MINIO=0，跳过 MinIO 初始化')
            return

        client = boto3.client(
            's3',
            endpoint_url=settings.MINIO_ENDPOINT,
            aws_access_key_id=settings.MINIO_ACCESS_KEY,
            aws_secret_access_key=settings.MINIO_SECRET_KEY,
            region_name=getattr(settings, 'AWS_S3_REGION_NAME', 'us-east-1'),
            config=Config(s3={'addressing_style': 'path'}, signature_version='s3v4'),
        )
        bucket = settings.MINIO_BUCKET
        last_error = None
        for attempt in range(1, 31):
            try:
                try:
                    client.head_bucket(Bucket=bucket)
                except ClientError as exc:
                    code = str(exc.response.get('Error', {}).get('Code', ''))
                    if code in ('404', 'NoSuchBucket'):
                        client.create_bucket(Bucket=bucket)
                        self.stdout.write(f'已创建 bucket：{bucket}')
                    else:
                        raise
                policy = {
                    'Version': '2012-10-17',
                    'Statement': [{
                        'Effect': 'Allow',
                        'Principal': {'AWS': ['*']},
                        'Action': ['s3:GetObject'],
                        'Resource': [f'arn:aws:s3:::{bucket}/*'],
                    }],
                }
                client.put_bucket_policy(Bucket=bucket, Policy=json.dumps(policy))
                self.stdout.write(self.style.SUCCESS(f'MinIO bucket 已就绪：{bucket}'))
                return
            except (BotoCoreError, ClientError, OSError) as exc:
                last_error = exc
                self.stdout.write(f'等待 MinIO（{attempt}/30）...')
                time.sleep(2)
        raise CommandError(f'MinIO 初始化失败：{last_error}')
