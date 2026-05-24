"""Integration tests: full auth flow + profile access."""
import pytest

pytestmark = pytest.mark.integration


class TestIntegrationAuthFlow:
    def test_login_returns_token(self, test_client_integration):
        """POST /auth/login returns a valid JWT token."""
        response = test_client_integration.post(
            '/api/auth/login',
            json={'username': 'admin', 'password': 'admin123'},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['code'] == 1
        assert 'token' in data['data']
        assert 'userinfo' in data['data']
        assert data['data']['userinfo']['username'] == 'admin'

    def test_unauthenticated_profile_denied(self, test_client_integration):
        """GET /users/profile without token returns 401."""
        response = test_client_integration.get('/api/users/profile')
        assert response.status_code == 401

    def test_logout(self, authenticated_client, test_client_integration):
        """POST /auth/logout succeeds."""
        response = authenticated_client.post('/api/auth/logout')
        assert response.status_code == 200
        data = response.get_json()
        assert data['code'] == 1