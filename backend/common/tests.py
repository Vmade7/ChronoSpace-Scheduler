import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from users.models import User


class CommonApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='common_user', password='pass1234',
            role=User.ROLE_STUDENT, name='通用用户',
        )
        self.client = APIClient()

    def test_health_is_public(self):
        response = APIClient().get('/api/common/health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['status'], 'ok')

    def test_upload_requires_login_and_file(self):
        response = APIClient().post('/api/common/upload/')
        self.assertEqual(response.status_code, 401)
        self.client.force_authenticate(self.user)
        response = self.client.post('/api/common/upload/', {}, format='multipart')
        self.assertEqual(response.status_code, 400)

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_upload_image_and_file(self):
        self.client.force_authenticate(self.user)
        image = SimpleUploadedFile('cover.png', b'\x89PNG\r\n\x1a\n', content_type='image/png')
        response = self.client.post('/api/common/upload/', {'file': image}, format='multipart')
        self.assertEqual(response.status_code, 200)
        payload = response.json()['data']
        self.assertTrue(payload['url'].endswith('.png'))
        self.assertEqual(payload['original_name'], 'cover.png')

        document = SimpleUploadedFile('notice.pdf', b'%PDF-1.4 test', content_type='application/pdf')
        response = self.client.post('/api/common/upload/', {'file': document}, format='multipart')
        self.assertEqual(response.status_code, 200)
        self.assertIn('/files/', response.json()['data']['url'])

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_upload_rejects_unsupported_image_extension(self):
        self.client.force_authenticate(self.user)
        bad = SimpleUploadedFile('cover.svg', b'<svg/>', content_type='image/svg+xml')
        response = self.client.post('/api/common/upload/', {'file': bad}, format='multipart')
        self.assertEqual(response.status_code, 400)
