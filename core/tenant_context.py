import threading
from contextlib import contextmanager

_tenant_ctx = threading.local()


def set_current_tenant(tenant_id):
    """Set the current tenant id for this thread/process."""
    _tenant_ctx.tenant_id = int(tenant_id) if tenant_id is not None else None


def get_current_tenant():
    """Get the current tenant id for this thread/process or None."""
    return getattr(_tenant_ctx, 'tenant_id', None)


def clear_current_tenant():
    """Clear the current tenant id from the thread/process."""
    if hasattr(_tenant_ctx, 'tenant_id'):
        del _tenant_ctx.tenant_id


@contextmanager
def tenant_context(tenant_id):
    """Context manager for temporary tenant context.
    
    Usage:
        with tenant_context(tenant_id):
            # Operations within this block will use the specified tenant
            pass
    """
    previous_tenant = get_current_tenant()
    try:
        if tenant_id is not None:
            set_current_tenant(tenant_id)
        yield
    finally:
        if tenant_id is not None:
            if previous_tenant is not None:
                set_current_tenant(previous_tenant)
            else:
                clear_current_tenant()
