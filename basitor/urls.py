from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.views import health_check, TenantViewSet
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

# Create a router and register our viewsets with it.
router = DefaultRouter()
router.register(r'tenants', TenantViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('health/', health_check, name='health'),
    path('api/', include('rest_framework.urls')),  # DRF browsable API login/logout views
    # JWT token endpoints for programmatic access (Postman, curl, etc.)
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/v1/', include(router.urls)),  # Our API endpoints
]
