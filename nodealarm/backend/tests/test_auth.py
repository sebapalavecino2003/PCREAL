import pytest
from django.contrib.auth.models import User
from apps.users.models import Profile


class TestIT11LoginValidCredentials:
    def test_login_returns_success(self, api_client, db, admin_user):
        response = api_client.post('/api/auth/login/', {
            'username': 'admin',
            'password': 'admin123',
        }, format='json')
        assert response.status_code == 200
        data = response.json()
        assert data['success'] is True
        assert data['username'] == 'admin'
        assert data['role'] == 'admin'

    def test_login_creates_session(self, api_client, db, admin_user):
        response = api_client.post('/api/auth/login/', {
            'username': 'admin',
            'password': 'admin123',
        }, format='json')
        assert response.status_code == 200
        assert 'sessionid' in response.cookies


class TestIT12LoginInvalidCredentials:
    def test_wrong_password_returns_401(self, api_client, db, admin_user):
        response = api_client.post('/api/auth/login/', {
            'username': 'admin',
            'password': 'wrongpass',
        }, format='json')
        assert response.status_code == 401
        data = response.json()
        assert data['success'] is False

    def test_nonexistent_user_returns_401(self, api_client, db):
        response = api_client.post('/api/auth/login/', {
            'username': 'nobody',
            'password': 'anything',
        }, format='json')
        assert response.status_code == 401

    def test_no_session_created(self, api_client, db, admin_user):
        response = api_client.post('/api/auth/login/', {
            'username': 'admin',
            'password': 'wrong',
        }, format='json')
        assert 'sessionid' not in response.cookies or response.cookies['sessionid'].value == ''
