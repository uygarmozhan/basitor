from django.db import models
from django.utils import timezone

from .tenant_context import get_current_tenant


class Tenant(models.Model):
    name = models.CharField(max_length=200, unique=True)
    tenant_max_users = models.IntegerField(default=50)
    subscription_plan = models.CharField(max_length=50, blank=True, null=True)
    subscription_expires = models.DateField(blank=True, null=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class TenantQuerySet(models.QuerySet):
    def for_current_tenant(self):
        tenant_id = get_current_tenant()
        if tenant_id:
            return self.filter(tenant_id=tenant_id)
        return self


class TenantManager(models.Manager):
    def get_queryset(self):
        return TenantQuerySet(self.model, using=self._db).for_current_tenant()


class TenantBaseModel(models.Model):
    tenant = models.ForeignKey('core.Tenant', on_delete=models.CASCADE)

    objects = TenantManager()

    class Meta:
        abstract = True


class Project(TenantBaseModel):
    code = models.CharField(max_length=50)
    name = models.CharField(max_length=200)
    country = models.CharField(max_length=100, blank=True, null=True)
    base_currency = models.CharField(max_length=3, default='USD')
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = (('tenant', 'code'),)

    def __str__(self):
        return f"{self.code} - {self.name}"
