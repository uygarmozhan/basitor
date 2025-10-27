from django.test import TestCase
from django.test import RequestFactory
from django.http import HttpResponse
from django.db import IntegrityError
from django.utils import timezone
import jwt
from datetime import datetime
from core.tenant_context import set_current_tenant, clear_current_tenant, tenant_context
from core.models import Tenant, Project
from core.middleware import TenantMiddleware


def dummy_view(request):
    return HttpResponse()


class TenantIsolationTest(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.tenant_a = Tenant.objects.create(name='Tenant A')
        self.tenant_b = Tenant.objects.create(name='Tenant B')

        # Create projects under each tenant
        self.project_a1 = Project.objects.create(tenant=self.tenant_a, code='A01', name='Project A1')
        self.project_a2 = Project.objects.create(tenant=self.tenant_a, code='A02', name='Project A2')
        self.project_b1 = Project.objects.create(tenant=self.tenant_b, code='B01', name='Project B1')
        
        from django.conf import settings
        # Create a sample JWT token with tenant_id using the actual secret key
        secret_key = getattr(settings, 'SIMPLE_JWT', {}).get('SIGNING_KEY', 
                                                            settings.SECRET_KEY)
        self.token_tenant_a = jwt.encode(
            {'tenant_id': self.tenant_a.id, 'exp': datetime(2030, 1, 1).timestamp()},
            secret_key,
            algorithm='HS256'
        )
        self.token_no_tenant = jwt.encode(
            {'exp': datetime(2030, 1, 1).timestamp()},
            secret_key,
            algorithm='HS256'
        )

    def tearDown(self):
        clear_current_tenant()

    def test_tenant_model_validation(self):
        """Test Tenant model constraints and validation"""
        # Test tenant with future expiry
        future_tenant = Tenant.objects.create(
            name='Future Tenant',
            subscription_expires=timezone.now().date().replace(year=2030)
        )
        self.assertTrue(future_tenant.active)
        
        # Test unique name constraint
        with self.assertRaises(IntegrityError):
            Tenant.objects.create(name='Future Tenant')  # Duplicate name

    def test_project_tenant_constraints(self):
        """Test Project model tenant-related constraints"""
        # Test unique code per tenant constraint
        Project.objects.create(tenant=self.tenant_b, code='A01', name='Project B2')  # OK: same code, different tenant
        with self.assertRaises(IntegrityError):
            Project.objects.create(tenant=self.tenant_a, code='A01', name='Project A3')  # Error: duplicate code in same tenant

    def test_middleware_jwt_extraction(self):
        """Test TenantMiddleware's JWT token handling"""
        middleware = TenantMiddleware(dummy_view)

        # Test valid JWT with tenant_id
        request = self.factory.get('/')
        request.META['HTTP_AUTHORIZATION'] = f'Bearer {self.token_tenant_a}'
        middleware.process_request(request)
        self.assertEqual(Project.objects.count(), 2)  # Should only see tenant A's projects

        # Test JWT without tenant_id
        request = self.factory.get('/')
        request.META['HTTP_AUTHORIZATION'] = f'Bearer {self.token_no_tenant}'
        middleware.process_request(request)
        self.assertIsNone(getattr(request, 'tenant_id', None))

        # Test invalid auth header format
        request = self.factory.get('/')
        request.META['HTTP_AUTHORIZATION'] = 'Invalid Format'
        middleware.process_request(request)
        self.assertIsNone(getattr(request, 'tenant_id', None))

        # Test missing auth header
        request = self.factory.get('/')
        middleware.process_request(request)
        self.assertIsNone(getattr(request, 'tenant_id', None))

    def test_query_filters_by_tenant_context(self):
        """Test that queries are filtered by tenant when context is set"""
        # Set tenant A in context
        set_current_tenant(self.tenant_a.id)
        qs = Project.objects.all()
        ids = set(qs.values_list('id', flat=True))
        self.assertIn(self.project_a1.id, ids)
        self.assertIn(self.project_a2.id, ids)
        self.assertNotIn(self.project_b1.id, ids)
        
        # Switch to tenant B
        set_current_tenant(self.tenant_b.id)
        qs = Project.objects.all()
        ids = set(qs.values_list('id', flat=True))
        self.assertIn(self.project_b1.id, ids)
        self.assertNotIn(self.project_a1.id, ids)
        self.assertNotIn(self.project_a2.id, ids)

    def test_no_tenant_context_returns_all(self):
        """Test that queries return all records when no tenant is set"""
        # Clear context - should return all projects (useful for management tasks)
        clear_current_tenant()
        qs = Project.objects.all()
        ids = set(qs.values_list('id', flat=True))
        self.assertIn(self.project_a1.id, ids)
        self.assertIn(self.project_b1.id, ids)

    def test_tenant_context_manager(self):
        """Test tenant context clearing after operations"""
        # Test basic context manager functionality
        with tenant_context(self.tenant_a.id):
            self.assertEqual(Project.objects.count(), 2)  # Should see only tenant A's projects
        self.assertEqual(Project.objects.count(), 3)  # Should see all projects after context exit

        # Test nested context
        with tenant_context(self.tenant_a.id):
            self.assertEqual(Project.objects.count(), 2)  # Should see tenant A's projects
            with tenant_context(self.tenant_b.id):
                self.assertEqual(Project.objects.count(), 1)  # Should see only tenant B's project
            self.assertEqual(Project.objects.count(), 2)  # Should be back to tenant A's projects
        
        # Verify final state
        self.assertEqual(Project.objects.count(), 3)  # Should see all projects again
        self.assertEqual(Project.objects.count(), 3)  # All projects after cleanup

    def test_bulk_operations(self):
        """Test tenant isolation in bulk operations"""
        set_current_tenant(self.tenant_a.id)
        
        # Bulk create should respect tenant context
        new_projects = [
            Project(tenant=self.tenant_a, code=f'BULK{i}', name=f'Bulk Project {i}')
            for i in range(3)
        ]
        Project.objects.bulk_create(new_projects)
        self.assertEqual(Project.objects.count(), 5)  # Original 2 + 3 new for tenant A
        
        # Verify tenant B still only sees their projects
        set_current_tenant(self.tenant_b.id)
        self.assertEqual(Project.objects.count(), 1)
