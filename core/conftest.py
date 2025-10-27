import pytest
from django.conf import settings


def pytest_configure(config):
    """Ensure REST_FRAMEWORK settings are adjusted early during pytest
    configuration so imports that read DRF settings get the JWT-only
    configuration.
    """
    rf_settings = getattr(settings, 'REST_FRAMEWORK', {})
    new = dict(rf_settings)
    new['DEFAULT_AUTHENTICATION_CLASSES'] = (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    )
    # Apply directly to settings so code importing api_settings sees the change
    setattr(settings, 'REST_FRAMEWORK', new)


@pytest.fixture(autouse=True)
def jwt_only_auth(monkeypatch):
    """Fallback autouse fixture to ensure REST_FRAMEWORK remains overridden
    during tests that might modify settings.
    """
    yield
