"""Integration tests: Flask app lifecycle + DuckDB health."""
import pytest

pytestmark = pytest.mark.integration


class TestIntegrationHealth:
    def test_health_endpoint(self, test_client_integration):
        """Flask app starts and /api/health returns 200 with healthy status."""
        response = test_client_integration.get('/api/health')
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'healthy'
        assert 'timestamp' in data

    def test_login_succeeds(self, test_client_integration):
        """Default admin user can login after DuckDB initialization."""
        response = test_client_integration.post(
            '/api/auth/login',
            json={'username': 'admin', 'password': 'admin123'},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['code'] == 1
        assert 'token' in data['data']