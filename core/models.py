from django.db import models
from django.utils import timezone

from .tenant_context import get_current_tenant


from django.core.cache import cache
from django.utils import timezone
from django.conf import settings

class Tenant(models.Model):
    name = models.CharField(max_length=200, unique=True, db_index=True)
    tenant_max_users = models.IntegerField(default=50)
    subscription_plan = models.CharField(max_length=50, blank=True, null=True, db_index=True)
    subscription_expires = models.DateField(blank=True, null=True, db_index=True)
    active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=['subscription_plan', 'active']),
            models.Index(fields=['subscription_expires', 'active']),
        ]
    # Optional tenant-level admin user (nullable). Stored as FK to the
    # project's user model. Use SET_NULL to avoid cascade deletes.
    tenant_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='admin_of_tenants',
    )

    def __str__(self):
        return self.name

    @property
    def is_subscription_active(self):
        """Check if tenant's subscription is active."""
        if not self.subscription_expires:
            return True
        return self.subscription_expires >= timezone.now().date()

    def save(self, *args, **kwargs):
        """Override save to handle cache invalidation."""
        cache_key = f'tenant:{self.pk}' if self.pk else None
        super().save(*args, **kwargs)
        if cache_key:
            cache.delete(cache_key)

    @classmethod
    def get_cached(cls, tenant_id):
        """Get tenant by ID with caching."""
        cache_key = f'tenant:{tenant_id}'
        tenant = cache.get(cache_key)
        if tenant is None:
            try:
                tenant = cls.objects.get(id=tenant_id)
                cache.set(cache_key, tenant, timeout=3600)  # Cache for 1 hour
            except cls.DoesNotExist:
                return None
        return tenant


from django.db.models import F, Q
from django.core.cache import cache
from functools import wraps
import hashlib
import json

def cache_queryset(timeout=3600):
    """Decorator for caching queryset results."""
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            # Create a cache key based on the function name, args, and current tenant
            tenant_id = get_current_tenant()
            key_parts = [
                func.__name__,
                str(tenant_id),
                str(args),
                str(sorted(kwargs.items()))
            ]
            cache_key = f"qs_cache:{hashlib.md5(json.dumps(key_parts).encode()).hexdigest()}"
            
            result = cache.get(cache_key)
            if result is None:
                result = func(self, *args, **kwargs)
                cache.set(cache_key, result, timeout)
            return result
        return wrapper
    return decorator

class TenantQuerySet(models.QuerySet):
    def for_current_tenant(self):
        """Filter queryset by current tenant if one is set."""
        tenant_id = get_current_tenant()
        if tenant_id:
            return self.filter(tenant_id=tenant_id)
        return self

    def bulk_create(self, objs, **kwargs):
        """Override bulk_create to ensure tenant_id is set for all objects."""
        tenant_id = get_current_tenant()
        if tenant_id:
            for obj in objs:
                if not obj.tenant_id:
                    obj.tenant_id = tenant_id
        return super().bulk_create(objs, **kwargs)

    def bulk_update(self, objs, fields, **kwargs):
        """Override bulk_update to ensure we're only updating current tenant's objects."""
        tenant_id = get_current_tenant()
        if tenant_id:
            objs = [obj for obj in objs if obj.tenant_id == tenant_id]
        return super().bulk_update(objs, fields, **kwargs)

    @cache_queryset(timeout=300)  # Cache for 5 minutes
    def active(self):
        """Get only active records."""
        return self.filter(active=True)

    def inactive(self):
        """Get only inactive records."""
        return self.filter(active=False)

    def recent(self, days=30):
        """Get records from the last N days."""
        cutoff = timezone.now() - timezone.timedelta(days=days)
        return self.filter(created_at__gte=cutoff)

    def search(self, query):
        """
        Generic search across common fields.
        Override in specific querysets for custom search behavior.
        """
        if hasattr(self.model, 'name'):
            return self.filter(name__icontains=query)
        return self

    def prefetch_related_tenant(self):
        """Optimize queries that need tenant information."""
        return self.select_related('tenant')


class TenantManager(models.Manager):
    def get_queryset(self):
        """Return a queryset filtered by the current tenant."""
        return TenantQuerySet(self.model, using=self._db).for_current_tenant()

    def bulk_create(self, objs, **kwargs):
        """Ensure bulk_create respects tenant isolation."""
        return self.get_queryset().bulk_create(objs, **kwargs)

    def bulk_update(self, objs, fields, **kwargs):
        """Ensure bulk_update respects tenant isolation."""
        return self.get_queryset().bulk_update(objs, fields, **kwargs)


class TenantBaseModel(models.Model):
    tenant = models.ForeignKey('core.Tenant', on_delete=models.CASCADE)

    objects = TenantManager()

    class Meta:
        abstract = True


class Project(TenantBaseModel):
    code = models.CharField(max_length=50, db_index=True)
    name = models.CharField(max_length=200, db_index=True)
    country = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    base_currency = models.CharField(max_length=3, default='USD')
    active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        unique_together = (('tenant', 'code'),)
        indexes = [
            models.Index(fields=['tenant', 'active']),
            models.Index(fields=['tenant', 'country']),
            models.Index(fields=['tenant', 'created_at']),
        ]
        ordering = ['-created_at']  # Default ordering

    def __str__(self):
        return f"{self.code} - {self.name}"
