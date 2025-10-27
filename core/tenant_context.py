import threading

_tenant_ctx = threading.local()


def set_current_tenant(tenant_id):
    """Set the current tenant id for this thread/process."""
    _tenant_ctx.tenant_id = int(tenant_id) if tenant_id is not None else None


def get_current_tenant():
    """Get the current tenant id for this thread/process or None."""
    return getattr(_tenant_ctx, 'tenant_id', None)


def clear_current_tenant():
    if hasattr(_tenant_ctx, 'tenant_id'):
        del _tenant_ctx.tenant_id
