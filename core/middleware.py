import jwt
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
from .tenant_context import set_current_tenant, clear_current_tenant


class TenantMiddleware(MiddlewareMixin):
    """Extract tenant_id from JWT token (Authorization: Bearer <token>) and set
    it into a thread-local context so model managers can filter automatically.

    IMPORTANT: This middleware decodes the JWT without signature verification to
    extract tenant_id. In production you may want to validate tokens or use the
    same token backend as your authentication layer.
    """

    def process_request(self, request):
        # Clear any existing context
        clear_current_tenant()

        auth = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth:
            return

        parts = auth.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return

        token = parts[1]
        try:
            # decode without verification to extract claims
            payload = jwt.decode(token, options={"verify_signature": False})
            tenant_id = payload.get('tenant_id')
            if tenant_id is not None:
                set_current_tenant(tenant_id)
        except Exception:
            # If token can't be decoded, leave tenant unset
            return

    def process_response(self, request, response):
        # Clear after request to avoid leakage between requests in same thread
        clear_current_tenant()
        return response
