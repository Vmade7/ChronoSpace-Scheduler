from django.test import TestCase
from rest_framework.test import APIClient

from resources.models import BundleTemplate, BundleTemplateItem, Equipment, Venue
from users.models import User


class ResourceApiTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='resource_admin', password='pass1234',
            role=User.ROLE_ADMIN, name='资源管理员',
        )
        self.user = User.objects.create_user(
            username='resource_user', password='pass1234',
            role=User.ROLE_STUDENT, name='普通用户',
        )
        self.venue = Venue.objects.create(name='测试场地', code='RES-V1', capacity=50)
        self.equipment = Equipment.objects.create(
            name='测试设备', code='RES-E1', type=Equipment.TYPE_PROJECTOR,
            total_count=5, available_count=5,
        )
        self.template = BundleTemplate.objects.create(
            name='测试模板', venue_type=Venue.TYPE_CLASSROOM,
            item_type=BundleTemplate.ITEM_TYPE_EQUIPMENT,
        )
        BundleTemplateItem.objects.create(
            template=self.template, equipment=self.equipment,
            quantity=1, is_required=True,
        )
        self.admin_client = APIClient()
        self.admin_client.force_authenticate(self.admin)
        self.user_client = APIClient()
        self.user_client.force_authenticate(self.user)

    def test_venue_crud(self):
        self.assertEqual(self.user_client.get('/api/venues/').status_code, 200)
        self.assertEqual(self.user_client.post('/api/venues/', {'name': 'x'}, format='json').status_code, 403)
        response = self.admin_client.post('/api/venues/', {
            'name': '新场地', 'code': 'RES-V2', 'type': Venue.TYPE_CLASSROOM,
            'capacity': 80, 'location': '测试楼',
        }, format='json')
        self.assertEqual(response.status_code, 201)
        venue_id = response.json()['data']['id']
        self.assertEqual(self.admin_client.get(f'/api/venues/{venue_id}/').status_code, 200)
        self.assertEqual(self.admin_client.patch(
            f'/api/venues/{venue_id}/', {'capacity': 90}, format='json').status_code, 200)
        self.assertEqual(self.admin_client.delete(f'/api/venues/{venue_id}/').status_code, 204)

    def test_blank_venue_code_can_repeat(self):
        for index in range(2):
            response = self.admin_client.post('/api/venues/', {
                'name': f'无编号场地{index}', 'code': '', 'type': Venue.TYPE_CLASSROOM,
                'capacity': 30, 'location': '',
            }, format='json')
            self.assertEqual(response.status_code, 201)
            self.assertIsNone(response.json()['data']['code'])

    def test_equipment_crud(self):
        self.assertEqual(self.user_client.get('/api/equipment/').status_code, 200)
        response = self.admin_client.post('/api/equipment/', {
            'name': '新设备', 'code': 'RES-E2', 'type': Equipment.TYPE_MICROPHONE,
            'total_count': 3, 'available_count': 3,
        }, format='json')
        self.assertEqual(response.status_code, 201)
        equipment_id = response.json()['data']['id']
        self.assertEqual(self.admin_client.get(f'/api/equipment/{equipment_id}/').status_code, 200)
        self.assertEqual(self.admin_client.patch(
            f'/api/equipment/{equipment_id}/', {'available_count': 2}, format='json').status_code, 200)
        self.assertEqual(self.admin_client.delete(f'/api/equipment/{equipment_id}/').status_code, 204)

    def test_search_and_filter(self):
        response = self.user_client.get('/api/equipment/', {'search': '测试设备', 'type': 'PROJECTOR'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['count'], 1)
        response = self.user_client.get('/api/venues/', {'search': '测试场地', 'type': 'CLASSROOM'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['data']['count'], 1)

    def test_bundle_template_crud(self):
        self.assertEqual(self.user_client.get('/api/bundles/templates/').status_code, 200)
        second_equipment = Equipment.objects.create(
            name='测试麦克风', code='RES-E2', type=Equipment.TYPE_MICROPHONE,
            total_count=3, available_count=3,
        )
        response = self.admin_client.post('/api/bundles/templates/', {
            'name': '新模板', 'venue_type': Venue.TYPE_AUDITORIUM,
            'item_type': BundleTemplate.ITEM_TYPE_EQUIPMENT,
            'items': [
                {'equipment': self.equipment.id, 'quantity': 2, 'is_required': True},
                {'equipment': second_equipment.id, 'quantity': 1, 'is_required': False},
            ],
        }, format='json')
        self.assertEqual(response.status_code, 201)
        data = response.json()['data']
        template_id = data['id']
        self.assertEqual(len(data['items']), 2)
        self.assertEqual(self.admin_client.get(f'/api/bundles/templates/{template_id}/').status_code, 200)

        response = self.admin_client.put(f'/api/bundles/templates/{template_id}/', {
            'name': '新模板改', 'venue_type': Venue.TYPE_AUDITORIUM,
            'item_type': BundleTemplate.ITEM_TYPE_EQUIPMENT,
            'items': [{'equipment': self.equipment.id, 'quantity': 3, 'is_required': True}],
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()['data']['items']), 1)

        response = self.admin_client.post('/api/bundles/templates/', {
            'name': '重复设备模板', 'items': [
                {'equipment': self.equipment.id, 'quantity': 1},
                {'equipment': self.equipment.id, 'quantity': 2},
            ],
        }, format='json')
        self.assertEqual(response.status_code, 400)

        self.assertEqual(self.admin_client.delete(f'/api/bundles/templates/{template_id}/').status_code, 204)
