import jwt
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
from .tenant_context import set_current_tenant, clear_current_tenant


import logging
from django.core.cache import cache

logger = logging.getLogger(__name__)

class TenantMiddleware(MiddlewareMixin):
    """Extract tenant_id from JWT token and manage tenant context with caching.
    
    This middleware:
    1. Validates JWT tokens and extracts tenant_id
    2. Caches token validation results
    3. Sets tenant context for request duration
    4. Provides tenant information to the request object
    """

    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.get_response = get_response
        # Cache timeouts
        self.token_cache_timeout = getattr(settings, 'TOKEN_CACHE_TIMEOUT', 300)  # 5 minutes

    def _get_cached_token_data(self, token):
        """Get cached token validation results."""
        cache_key = f'token_data:{token[:32]}'  # Use first 32 chars as key
        return cache.get(cache_key)

    def _cache_token_data(self, token, data):
        """Cache token validation results."""
        cache_key = f'token_data:{token[:32]}'
        cache.set(cache_key, data, timeout=self.token_cache_timeout)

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
        
        # Try to get cached token data
        token_data = self._get_cached_token_data(token)
        
        if token_data is None:
            try:
                # Get the secret key from settings
                secret_key = getattr(settings, 'SIMPLE_JWT', {}).get('SIGNING_KEY', 
                                                                    settings.SECRET_KEY)
                # Decode and verify the token
                payload = jwt.decode(token, secret_key, algorithms=['HS256'])
                tenant_id = payload.get('tenant_id')
                
                if tenant_id is not None:
                    try:
                        # Cache successful validation
                        token_data = {'tenant_id': tenant_id, 'valid': True}
                        self._cache_token_data(token, token_data)
                        
                        # Set tenant context
                        set_current_tenant(tenant_id)
                        
                        # Prefetch tenant if needed
                        if getattr(settings, 'TENANT_PREFETCH', False):
                            from .models import Tenant
                            request.tenant = Tenant.get_cached(tenant_id)
                    except Exception as e:
                        logger.error(f"Error setting tenant context: {e}", exc_info=True)
                        clear_current_tenant()
                
            except jwt.InvalidTokenError:
                # Cache invalid token result
                token_data = {'valid': False}
                self._cache_token_data(token, token_data)
                return
                
            except Exception as e:
                logger.error(f"Error processing JWT: {e}", exc_info=True)
                return
        
        elif token_data.get('valid'):
            # Use cached validation result
            tenant_id = token_data.get('tenant_id')
            if tenant_id:
                set_current_tenant(tenant_id)

    def process_response(self, request, response):
        # Clear after request to avoid leakage between requests in same thread
        clear_current_tenant()
        return response
