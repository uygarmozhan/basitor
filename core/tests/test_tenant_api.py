from datetime import date
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from core.models import Tenant

User = get_user_model()

class TenantAPITest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        # Create a superuser for admin operations
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='adminpass123'
        )
        # Create a regular user
        self.regular_user = User.objects.create_user(
            username='user',
            email='user@example.com',
            password='userpass123'
        )
        # Create an initial tenant
        self.tenant = Tenant.objects.create(
            name='Existing Tenant',
            subscription_expires=timezone.now().date().replace(year=2030)
        )

    def test_tenant_list(self):
        """Test tenant listing endpoint"""
        # Unauthenticated access should fail
        response = self.client.get(reverse('tenant-list'))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Regular user access should fail
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(reverse('tenant-list'))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Admin access should succeed
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get(reverse('tenant-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], 'Existing Tenant')

    def test_tenant_create(self):
        """Test tenant creation endpoint"""
        tenant_data = {
            'name': 'New Tenant',
            'subscription_plan': 'basic',
            'tenant_max_users': 50,
            'subscription_expires': '2030-12-31'
        }

        # Unauthenticated access should fail
        response = self.client.post(reverse('tenant-list'), tenant_data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Regular user access should fail
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.post(reverse('tenant-list'), tenant_data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Admin should be able to create tenant
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post(reverse('tenant-list'), tenant_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'New Tenant')
        
        # Verify duplicate name is rejected
        response = self.client.post(reverse('tenant-list'), tenant_data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_tenant_detail(self):
        """Test tenant detail endpoint"""
        # Unauthenticated access should fail
        response = self.client.get(reverse('tenant-detail', args=[self.tenant.id]))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Regular user access should fail
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(reverse('tenant-detail', args=[self.tenant.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Admin access should succeed
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get(reverse('tenant-detail', args=[self.tenant.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Existing Tenant')

    def test_tenant_update(self):
        """Test tenant update endpoint"""
        update_data = {
            'name': 'Updated Tenant',
            'subscription_plan': 'premium',
            'tenant_max_users': 100,
            'subscription_expires': '2031-12-31'
        }

        # Unauthenticated access should fail
        response = self.client.put(
            reverse('tenant-detail', args=[self.tenant.id]), 
            update_data
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Regular user access should fail
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.put(
            reverse('tenant-detail', args=[self.tenant.id]), 
            update_data
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Admin should be able to update tenant
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.put(
            reverse('tenant-detail', args=[self.tenant.id]), 
            update_data
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Updated Tenant')
        self.assertEqual(response.data['subscription_expires'], '2031-12-31')

    def test_tenant_validation(self):
        """Test tenant validation rules"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test invalid expiry date
        response = self.client.post(reverse('tenant-list'), {
            'name': 'Invalid Tenant',
            'subscription_plan': 'basic',
            'tenant_max_users': 50,
            'subscription_expires': '2020-12-31'  # Past date
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Test missing required field
        response = self.client.post(reverse('tenant-list'), {
            'subscription_plan': 'basic',
            'tenant_max_users': 50,
            'subscription_expires': '2030-12-31'  # Missing name
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)