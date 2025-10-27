from rest_framework import serializers
from django.utils import timezone
from .models import Tenant

class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ['id', 'name', 'tenant_max_users', 'subscription_plan', 'subscription_expires', 'active', 'created_at']
        read_only_fields = ['id', 'active', 'created_at']

    def validate_subscription_expires(self, value):
        """
        Validate that subscription_expires is not in the past
        """
        if value < timezone.now().date():
            raise serializers.ValidationError(
                "Subscription expiry date cannot be in the past."
            )
        return value