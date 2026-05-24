"""Integration test fixtures — real Flask app with DuckDB."""
import os
import sys
import pytest

# Ensure the backend package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

# Ensure test data directory exists
_TEST_DATA_DIR = os.path.join(os.path.dirname(__file__), '_integration_data')


@pytest.fixture(scope='session')
def flask_app_integration():
    """Create Flask app with real DuckDB for integration tests."""
    os.makedirs(_TEST_DATA_DIR, exist_ok=True)
    os.environ['AXIQUANT_DATA_DIR'] = _TEST_DATA_DIR
    os.environ['SECRET_KEY'] = 'test-integration-secret-key-32bytes!!'
    os.environ['ADMIN_USER'] = 'admin'
    os.environ['ADMIN_PASSWORD'] = 'admin123'

    from app import create_app
    app = create_app()
    app.config['TESTING'] = True
    yield app

    # Cleanup: remove test data dir
    import shutil
    if os.path.exists(_TEST_DATA_DIR):
        shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)


@pytest.fixture(scope='session')
def test_client_integration(flask_app_integration):
    """Flask test client for integration tests."""
    return flask_app_integration.test_client()


@pytest.fixture(scope='session')
def authenticated_client(test_client_integration):
    """Flask test client authenticated as admin user."""
    # Login as admin to get token
    response = test_client_integration.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'admin123'},
    )
    data = response.get_json()
    token = data.get('data', {}).get('token') if data.get('code') == 1 else None
    assert token is not None, f"Admin login failed: {data}"

    class AuthenticatedClient:
        def __init__(self, client, auth_token):
            self._client = client
            self._token = auth_token

        def get(self, url, **kwargs):
            kwargs.setdefault('headers', {})
            kwargs['headers']['Authorization'] = f'Bearer {self._token}'
            return self._client.get(url, **kwargs)

        def post(self, url, **kwargs):
            kwargs.setdefault('headers', {})
            kwargs['headers']['Authorization'] = f'Bearer {self._token}'
            return self._client.post(url, **kwargs)

        def put(self, url, **kwargs):
            kwargs.setdefault('headers', {})
            kwargs['headers']['Authorization'] = f'Bearer {self._token}'
            return self._client.put(url, **kwargs)

        def delete(self, url, **kwargs):
            kwargs.setdefault('headers', {})
            kwargs['headers']['Authorization'] = f'Bearer {self._token}'
            return self._client.delete(url, **kwargs)

    return AuthenticatedClient(test_client_integration, token)