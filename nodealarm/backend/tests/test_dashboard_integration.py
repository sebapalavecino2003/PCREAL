import pytest
from django.utils import timezone
from django.contrib.auth.models import User
from rest_framework import status

from apps.users.models import Profile
from apps.nodes.models import Node
from apps.telemetry.models import Telemetry
from apps.alerts.models import Alert
from apps.logs.models import Log
from apps.thresholds.models import Threshold


class TestDILoginFlow:
    def test_login_response_shape_matches_dashboard_expectations(self, api_client, db):
        User.objects.create_user(username='oper', password='pass123')
        Profile.objects.create(user=User.objects.get(username='oper'), role='operator')

        resp = api_client.post('/api/auth/login/', {
            'username': 'oper', 'password': 'pass123',
        }, format='json')

        assert resp.status_code == 200
        body = resp.json()
        assert 'success' in body
        assert 'username' in body
        assert 'role' in body
        assert body['username'] == 'oper'
        assert body['role'] == 'operator'
        assert body['success'] is True

    def test_login_sets_session_cookie_for_subsequent_requests(self, api_client, db):
        User.objects.create_user(username='oper', password='pass123')
        Profile.objects.create(user=User.objects.get(username='oper'), role='operator')

        resp = api_client.post('/api/auth/login/', {
            'username': 'oper', 'password': 'pass123',
        }, format='json')
        assert resp.status_code == 200
        sessionid = resp.cookies.get('sessionid')
        assert sessionid is not None and sessionid.value

    def test_login_failure_response_shape(self, api_client, db):
        resp = api_client.post('/api/auth/login/', {
            'username': 'no', 'password': 'matter',
        }, format='json')
        assert resp.status_code == 401
        body = resp.json()
        assert 'success' in body
        assert body['success'] is False

    def test_logout_clears_session(self, authenticated_admin_client, api_client, db, admin_user):
        resp = api_client.post('/api/auth/logout/', format='json')
        assert resp.status_code == 200
        body = resp.json()
        assert body['success'] is True

    def test_authenticated_request_after_login(self, api_client, db):
        User.objects.create_user(username='oper', password='pass123')
        Profile.objects.create(user=User.objects.get(username='oper'), role='operator')

        api_client.post('/api/auth/login/', {
            'username': 'oper', 'password': 'pass123',
        }, format='json')

        resp = api_client.get('/api/users/')
        assert resp.status_code == 200


class TestDIDashboardPage:
    def test_averages_response_shape_matches_dashboard(self, api_client, db):
        resp = api_client.get('/api/telemetry/averages/')
        assert resp.status_code == 200
        body = resp.json()
        assert 'total_nodes' in body
        assert 'online_nodes' in body
        assert 'offline_nodes' in body
        assert 'active_alerts' in body
        assert 'avg_temperature' in body
        assert 'avg_humidity' in body
        assert isinstance(body['total_nodes'], int)
        assert isinstance(body['online_nodes'], int)
        assert isinstance(body['offline_nodes'], int)
        assert isinstance(body['active_alerts'], int)
        assert isinstance(body['avg_temperature'], float)
        assert isinstance(body['avg_humidity'], float)

    def test_dashboard_loads_averages_and_latest_together(self, api_client, db):
        node = Node.objects.create(node_id='dash-test', name='Dashboard Node', is_online=True)
        Telemetry.objects.create(node=node, temperature=26.0, humidity=55.0, gas=300, flame=False)

        avg_resp = api_client.get('/api/telemetry/averages/')
        lat_resp = api_client.get('/api/telemetry/latest/')

        assert avg_resp.status_code == 200
        assert lat_resp.status_code == 200

        avg = avg_resp.json()
        lat = lat_resp.json()
        assert avg['total_nodes'] == 1
        assert avg['online_nodes'] == 1
        assert len(lat) == 1
        assert lat[0]['node_name'] == 'Dashboard Node'

    def test_latest_telemetry_per_node_shape(self, api_client, db):
        node = Node.objects.create(node_id='n1', name='Node One', is_online=True)
        Telemetry.objects.create(node=node, temperature=25.0, humidity=60.0, gas=200, flame=True)

        resp = api_client.get('/api/telemetry/latest/')
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        entry = data[0]
        assert 'node_id' in entry
        assert 'node_name' in entry
        assert 'is_online' in entry
        assert 'temperature' in entry
        assert 'humidity' in entry
        assert 'gas' in entry
        assert 'flame' in entry
        assert 'timestamp' in entry
        assert entry['node_name'] == 'Node One'
        assert entry['is_online'] is True
        assert entry['flame'] is True

    def test_dashboard_real_time_table_columns(self, api_client, db):
        node = Node.objects.create(node_id='rt-1', name='RT Node', is_online=True)
        Telemetry.objects.create(node=node, temperature=22.5, humidity=58.0, gas=150, flame=False)

        resp = api_client.get('/api/telemetry/latest/')
        data = resp.json()
        entry = data[0]
        assert 'temperature' in entry
        assert 'humidity' in entry
        assert 'gas' in entry
        assert 'flame' in entry
        assert entry['temperature'] == 22.5
        assert entry['gas'] == 150
        assert entry['flame'] is False

    def test_historical_telemetry_shape_for_charts(self, api_client, db):
        node = Node.objects.create(node_id='hist-1', name='Hist Node')
        Telemetry.objects.create(node=node, temperature=23.0, humidity=50.0, gas=100)
        Telemetry.objects.create(node=node, temperature=24.0, humidity=51.0, gas=110)

        resp = api_client.get(f'/api/telemetry/historical/?node_id=hist-1&hours=24')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 2
        for point in data:
            assert 'timestamp' in point
            assert 'temperature' in point
            assert 'humidity' in point
            assert 'gas' in point
            assert 'flame' in point

    def test_historical_telemetry_empty_when_no_data(self, api_client, db):
        resp = api_client.get('/api/telemetry/historical/?node_id=nonexistent&hours=24')
        assert resp.status_code == 200
        assert resp.json() == []

    def test_csv_export_data_from_latest(self, api_client, db):
        node = Node.objects.create(node_id='csv-1', name='CSV Node')
        Telemetry.objects.create(node=node, temperature=27.0, humidity=65.0, gas=500, flame=False)

        resp = api_client.get('/api/telemetry/latest/')
        assert resp.status_code == 200
        data = resp.json()
        import io, csv
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
        csv_content = output.getvalue()
        assert 'node_name' in csv_content
        assert 'CSV Node' in csv_content
        assert '27.0' in csv_content


class TestDIAlertPages:
    def test_active_alerts_response_shape(self, api_client, db):
        node = Node.objects.create(node_id='alert-node')
        Alert.objects.create(
            node=node, alert_type='temperature', severity='critical',
            value=55.0, message='Temp critica', is_active=True,
        )

        resp = api_client.get('/api/telemetry/active-alerts/')
        assert resp.status_code == 200
        body = resp.json()
        assert 'alerts' in body
        assert isinstance(body['alerts'], list)
        if body['alerts']:
            alert = body['alerts'][0]
            assert 'node_name' in alert
            assert 'type' in alert
            assert 'level' in alert
            assert 'value' in alert
            assert 'message' in alert
            assert 'is_active' in alert
            assert 'created_at' in alert
            assert alert['is_active'] is True

    def test_historical_alerts_paginated_shape(self, api_client, db):
        node = Node.objects.create(node_id='hist-alert')
        for i in range(3):
            Alert.objects.create(
                node=node, alert_type='gas', severity='warning',
                value=3200, message=f'Alert {i}', is_active=False,
            )

        resp = api_client.get('/api/telemetry/alerts/historical/')
        assert resp.status_code == 200
        body = resp.json()
        assert 'count' in body
        assert 'results' in body
        assert body['count'] == 3
        assert len(body['results']) == 3
        for alert in body['results']:
            assert 'node_name' in alert
            assert 'type' in alert
            assert 'level' in alert

    def test_historical_alerts_filtering_as_dashboard_does(self, api_client, db):
        node = Node.objects.create(node_id='filt-node')
        Alert.objects.create(node=node, alert_type='temperature', severity='critical', value=55.0, message='Hot', is_active=False)
        Alert.objects.create(node=node, alert_type='gas', severity='warning', value=3000, message='Gas', is_active=False)

        resp = api_client.get('/api/telemetry/alerts/historical/?type=gas&days=30')
        assert resp.status_code == 200
        assert resp.json()['count'] == 1

    def test_alert_csv_export_columns(self, api_client, db):
        node = Node.objects.create(node_id='csv-alert')
        Alert.objects.create(node=node, alert_type='flame', severity='critical', value=1, message='Fire', is_active=False)

        resp = api_client.get('/api/telemetry/alerts/historical/')
        data = resp.json()
        results = data['results']
        import io, csv
        output = io.StringIO()
        if results:
            writer = csv.DictWriter(output, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
            csv_content = output.getvalue()
            assert 'node_name' in csv_content
            assert 'type' in csv_content
            assert 'level' in csv_content
            assert 'Fire' in csv_content


class TestDINodesPage:
    def test_nodes_list_shape(self, authenticated_admin_client, db):
        Node.objects.create(node_id='node-list-1', name='List Node', is_online=True)

        resp = authenticated_admin_client.get('/api/nodes/')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        node = data[0]
        assert 'id' in node
        assert 'node_id' in node
        assert 'name' in node
        assert 'is_online' in node
        assert 'last_seen' in node
        assert 'created_at' in node

    def test_nodes_list_online_status_as_dashboard_shows(self, authenticated_admin_client, db):
        Node.objects.create(node_id='online-1', name='Online Node', is_online=True)
        Node.objects.create(node_id='offline-1', name='Offline Node', is_online=False)

        resp = authenticated_admin_client.get('/api/nodes/')
        data = resp.json()
        online_nodes = [n for n in data if n['is_online']]
        offline_nodes = [n for n in data if not n['is_online']]
        assert len(online_nodes) == 1
        assert len(offline_nodes) == 1

    def test_register_node_flow_as_dashboard_does(self, authenticated_admin_client, db):
        resp = authenticated_admin_client.post('/api/nodes/register/', {
            'node_id': 'new-esp32', 'name': 'Living Room',
        }, format='json')
        assert resp.status_code == 200
        data = resp.json()
        assert data['node_id'] == 'new-esp32'
        assert data['name'] == 'Living Room'
        assert 'created' in data
        assert Node.objects.filter(node_id='new-esp32').exists()

    def test_rename_node_via_patch(self, authenticated_admin_client, db):
        node = Node.objects.create(node_id='rename-me', name='Old Name')

        resp = authenticated_admin_client.patch(
            f'/api/nodes/{node.id}/',
            {'name': 'New Name'},
            format='json',
        )
        assert resp.status_code == 200
        node.refresh_from_db()
        assert node.name == 'New Name'

    def test_register_response_shape_without_name(self, authenticated_admin_client, db):
        resp = authenticated_admin_client.post('/api/nodes/register/', {
            'node_id': 'bare-esp32', 'name': '',
        }, format='json')
        assert resp.status_code == 200
        data = resp.json()
        assert 'id' in data
        assert 'node_id' in data
        assert 'name' in data
        assert 'is_online' in data


class TestDISettingsPage:
    def test_thresholds_get_shape(self, authenticated_admin_client, db, sample_node):
        resp = authenticated_admin_client.get(
            f'/api/nodes/{sample_node.node_id}/thresholds/'
        )
        assert resp.status_code == 200
        data = resp.json()
        assert 'temperature_critical' in data
        assert 'gas_warning' in data
        assert 'gas_critical' in data
        assert 'buzzer_enabled' in data
        assert isinstance(data['temperature_critical'], float)
        assert isinstance(data['gas_warning'], int)
        assert isinstance(data['gas_critical'], int)
        assert isinstance(data['buzzer_enabled'], bool)

    def test_thresholds_put_flow_as_dashboard_does(self, authenticated_admin_client, db, sample_node):
        resp = authenticated_admin_client.put(
            f'/api/nodes/{sample_node.node_id}/thresholds/',
            {
                'temperature_critical': 45.0,
                'gas_warning': 2500,
                'gas_critical': 3500,
                'buzzer_enabled': False,
            },
            format='json',
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data['temperature_critical'] == 45.0
        assert data['gas_warning'] == 2500
        assert data['gas_critical'] == 3500
        assert data['buzzer_enabled'] is False

    def test_thresholds_defaults_for_new_node(self, authenticated_admin_client, db):
        node = Node.objects.create(node_id='fresh-node', name='Fresh')

        resp = authenticated_admin_client.get(
            f'/api/nodes/{node.node_id}/thresholds/'
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data['temperature_critical'] == 50.0
        assert data['gas_warning'] == 3000
        assert data['gas_critical'] == 4000
        assert data['buzzer_enabled'] is True

    def test_thresholds_update_creates_audit_log(self, authenticated_admin_client, db, sample_node):
        Log.objects.all().delete()
        authenticated_admin_client.put(
            f'/api/nodes/{sample_node.node_id}/thresholds/',
            {'temperature_critical': 60.0, 'gas_warning': 2000, 'gas_critical': 3000, 'buzzer_enabled': True},
            format='json',
        )
        assert Log.objects.filter(event_type='threshold_changed').exists()


class TestDIUsersPage:
    def test_users_list_shape(self, authenticated_admin_client, db, admin_user):
        resp = authenticated_admin_client.get('/api/users/')
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        user = data[0]
        assert 'id' in user
        assert 'username' in user
        assert 'role' in user
        assert 'is_active' in user
        assert 'date_joined' in user

    def test_create_user_as_admin(self, authenticated_admin_client, db):
        resp = authenticated_admin_client.post('/api/users/', {
            'username': 'newbie', 'password': 'pass123', 'role': 'operator',
        }, format='json')
        assert resp.status_code == 201
        data = resp.json()
        assert data['username'] == 'newbie'
        assert data['role'] == 'operator'

    def test_role_change_flow(self, authenticated_admin_client, db):
        target = User.objects.create_user(username='target', password='pass')
        Profile.objects.create(user=target, role='operator')

        resp = authenticated_admin_client.patch(
            f'/api/users/{target.id}/role/',
            {'role': 'admin'}, format='json',
        )
        assert resp.status_code == 200
        assert resp.json()['role'] == 'admin'

    def test_delete_user(self, authenticated_admin_client, db):
        target = User.objects.create_user(username='goner', password='pass')
        Profile.objects.create(user=target, role='operator')

        resp = authenticated_admin_client.delete(f'/api/users/{target.id}/')
        assert resp.status_code == 204
        assert not User.objects.filter(username='goner').exists()

    def test_operator_cannot_manage_users(self, authenticated_operator_client, db):
        resp = authenticated_operator_client.post('/api/users/', {
            'username': 'x', 'password': 'x', 'role': 'operator',
        }, format='json')
        assert resp.status_code == 403


class TestDILogsPage:
    def test_logs_list_paginated_shape(self, authenticated_admin_client, db, admin_user):
        Log.objects.create(event_type='login', description='Test', user=admin_user)

        resp = authenticated_admin_client.get('/api/logs/')
        assert resp.status_code == 200
        body = resp.json()
        assert 'count' in body
        assert 'results' in body
        assert body['count'] == 1
        log = body['results'][0]
        assert 'event_type' in log
        assert 'description' in log
        assert 'created_at' in log

    def test_logs_filter_by_event_type(self, authenticated_admin_client, db, admin_user):
        Log.objects.create(event_type='login', description='Login', user=admin_user)
        Log.objects.create(event_type='logout', description='Logout', user=admin_user)

        resp = authenticated_admin_client.get('/api/logs/?event_type=login')
        assert resp.json()['count'] == 1

    def test_logs_filter_by_date_as_dashboard_does(self, authenticated_admin_client, db, admin_user):
        Log.objects.create(event_type='login', description='Entry', user=admin_user)
        today = timezone.now().strftime('%Y-%m-%d')
        resp = authenticated_admin_client.get(f'/api/logs/?date_from={today}')
        assert resp.status_code == 200
        assert resp.json()['count'] == 1


class TestDIFullDashboardScenario:
    def test_authenticated_dashboard_loads_all_widgets(self, authenticated_admin_client, db):
        node = Node.objects.create(node_id='full-dash', name='Full', is_online=True)
        Telemetry.objects.create(node=node, temperature=25.0, humidity=60.0)

        a = api_client if False else authenticated_admin_client
        del a
        avg = authenticated_admin_client.get('/api/telemetry/averages/').json()
        lat = authenticated_admin_client.get('/api/telemetry/latest/').json()
        alerts = authenticated_admin_client.get('/api/telemetry/active-alerts/').json()
        nodes = authenticated_admin_client.get('/api/nodes/').json()
        logs = authenticated_admin_client.get('/api/logs/').json()

        assert avg['total_nodes'] >= 1
        assert avg['online_nodes'] >= 1
        assert len(lat) >= 1
        assert isinstance(alerts['alerts'], list)
        assert len(nodes) >= 1
        assert logs['count'] >= 0

    def test_unauthenticated_dashboard_public_endpoints(self, api_client, db):
        assert api_client.get('/api/telemetry/averages/').status_code == 200
        assert api_client.get('/api/telemetry/latest/').status_code == 200
        assert api_client.get('/api/telemetry/active-alerts/').status_code == 200
        assert api_client.get('/api/telemetry/alerts/historical/').status_code == 200
        assert api_client.get('/api/telemetry/historical/').status_code == 200
        assert api_client.get('/api/health/').status_code == 200

    def test_unauthenticated_dashboard_protected_endpoints(self, api_client, db):
        assert api_client.get('/api/nodes/').status_code == 403
        assert api_client.get('/api/users/').status_code == 403
        assert api_client.get('/api/logs/').status_code == 403

    def test_error_response_shapes(self, authenticated_admin_client, db):
        bad_login = authenticated_admin_client.post(
            '/api/auth/login/', {'username': '', 'password': ''}, format='json'
        )
        assert bad_login.status_code == 401
        assert 'success' in bad_login.json()
        assert bad_login.json()['success'] is False

        nonexistent = authenticated_admin_client.get('/api/nodes/nonexistent/thresholds/')
        assert nonexistent.status_code == 404

        bad_register = authenticated_admin_client.post(
            '/api/nodes/register/', {}, format='json'
        )
        assert bad_register.status_code == 400
