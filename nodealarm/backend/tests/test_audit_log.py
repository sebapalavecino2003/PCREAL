from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.utils import timezone
from apps.logs.models import Log


class TestIT13LoginLogoutCreatesAuditLog:
    def test_login_creates_log(self, api_client, db, admin_user):
        api_client.post('/api/auth/login/', {
            'username': 'admin',
            'password': 'admin123',
        }, format='json')

        log = Log.objects.filter(event_type='login').first()
        assert log is not None
        assert log.user == admin_user
        assert 'inició sesión' in log.description

    def test_logout_creates_log(self, api_client, db, admin_user):
        api_client.force_authenticate(user=admin_user)
        api_client.post('/api/auth/logout/', format='json')

        log = Log.objects.filter(event_type='logout').first()
        assert log is not None
        assert log.user == admin_user
        assert 'cerró sesión' in log.description


class TestIT14UserCrudCreatesAuditLog:
    def test_admin_creates_user_logs(self, authenticated_admin_client, db, admin_user):
        Log.objects.all().delete()
        response = authenticated_admin_client.post('/api/users/', {
            'username': 'newuser',
            'password': 'newpass123',
            'role': 'operator',
        }, format='json')
        assert response.status_code == 201

        log = Log.objects.filter(event_type='user_created').first()
        assert log is not None
        assert log.user == admin_user
        assert 'newuser' in log.description

    def test_admin_deletes_user_logs(self, authenticated_admin_client, db, admin_user):
        user_to_delete = User.objects.create_user(username='delete_me', password='pass123')
        Log.objects.all().delete()

        response = authenticated_admin_client.delete(f'/api/users/{user_to_delete.id}/')
        assert response.status_code == 204

        log = Log.objects.filter(event_type='user_deleted').first()
        assert log is not None
        assert log.user == admin_user
        assert 'delete_me' in log.description

    def test_admin_changes_role_logs(self, authenticated_admin_client, db, admin_user):
        target = User.objects.create_user(username='target', password='pass123')
        from apps.users.models import Profile
        Profile.objects.create(user=target, role='operator')

        Log.objects.all().delete()
        response = authenticated_admin_client.patch(
            f'/api/users/{target.id}/role/',
            {'role': 'admin'},
            format='json',
        )
        assert response.status_code == 200

        log = Log.objects.filter(event_type='user_role_changed').first()
        assert log is not None
        assert log.user == admin_user
        assert 'target' in log.description

    def test_operator_cannot_create_user(self, authenticated_operator_client, db):
        response = authenticated_operator_client.post('/api/users/', {
            'username': 'should_fail',
            'password': 'pass123',
            'role': 'operator',
        }, format='json')
        assert response.status_code == 403

    def test_operator_cannot_delete_user(self, authenticated_operator_client, db, admin_user):
        response = authenticated_operator_client.delete(f'/api/users/{admin_user.id}/')
        assert response.status_code == 403


class TestIT15LogListPaginatedAndFilterable:
    def test_log_list_returns_paginated_response(self, authenticated_admin_client, db):
        from tests.factories import LogFactory, UserFactory
        user = UserFactory()
        for i in range(5):
            LogFactory(user=user)

        response = authenticated_admin_client.get('/api/logs/')
        assert response.status_code == 200
        data = response.json()
        assert 'results' in data
        assert 'count' in data
        assert data['count'] == 5

    def test_log_filters_by_event_type(self, authenticated_admin_client, db, admin_user):
        Log.objects.create(event_type='login', description='Login', user=admin_user)
        Log.objects.create(event_type='login', description='Login 2', user=admin_user)
        Log.objects.create(event_type='logout', description='Logout', user=admin_user)

        response = authenticated_admin_client.get('/api/logs/?event_type=login')
        assert response.status_code == 200
        data = response.json()
        assert data['count'] == 2

    def test_log_filters_by_user(self, authenticated_admin_client, db, admin_user):
        from tests.factories import UserFactory
        other = UserFactory()
        Log.objects.create(event_type='login', description='Admin login', user=admin_user)
        Log.objects.create(event_type='login', description='Other login', user=other)

        response = authenticated_admin_client.get(f'/api/logs/?user={admin_user.id}')
        assert response.status_code == 200
        data = response.json()
        assert data['count'] == 1

    def test_log_filters_by_date_range(self, authenticated_admin_client, db, admin_user):
        Log.objects.create(event_type='login', description='Old', user=admin_user)
        Log.objects.create(event_type='login', description='Recent', user=admin_user)

        recent = timezone.now() - timedelta(hours=1)
        date_str = recent.strftime('%Y-%m-%d')
        response = authenticated_admin_client.get(f'/api/logs/?date_from={date_str}')
        assert response.status_code == 200
