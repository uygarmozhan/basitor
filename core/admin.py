from django.contrib import admin
from .models import Tenant, Project


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'subscription_plan', 'subscription_expires', 
                   'tenant_max_users', 'tenant_admin', 'active', 'created_at')
    list_filter = ('active', 'subscription_plan', 'tenant_admin')
    search_fields = ('name',)
    ordering = ('name',)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'tenant', 'country', 'base_currency', 
                   'active', 'created_at')
    list_filter = ('tenant', 'active', 'country')
    search_fields = ('code', 'name')
    ordering = ('tenant', 'code')
    raw_id_fields = ('tenant',)
