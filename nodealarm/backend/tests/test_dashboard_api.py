import pytest
from django.utils import timezone
from apps.nodes.models import Node
from apps.telemetry.models import Telemetry
from apps.alerts.models import Alert


class TestIT16AveragesEndpoint:
    def test_returns_zero_when_no_data(self, api_client, db):
        response = api_client.get('/api/telemetry/averages/')
        assert response.status_code == 200
        data = response.json()
        assert data['avg_temperature'] == 0
        assert data['avg_humidity'] == 0
        assert data['total_nodes'] == 0
        assert data['online_nodes'] == 0
        assert data['offline_nodes'] == 0
        assert data['active_alerts'] == 0

    def test_returns_correct_averages(self, api_client, db):
        from tests.factories import NodeFactory, TelemetryFactory
        node1 = NodeFactory(is_online=True)
        node2 = NodeFactory(is_online=True)
        TelemetryFactory(node=node1, temperature=30.0, humidity=70.0)
        TelemetryFactory(node=node2, temperature=20.0, humidity=50.0)

        response = api_client.get('/api/telemetry/averages/')
        assert response.status_code == 200
        data = response.json()
        assert data['avg_temperature'] == 25.0
        assert data['avg_humidity'] == 60.0
        assert data['total_nodes'] == 2
        assert data['online_nodes'] == 2
        assert data['offline_nodes'] == 0

    def test_counts_active_alerts(self, api_client, db):
        from tests.factories import NodeFactory, AlertFactory
        node = NodeFactory()
        AlertFactory(node=node, is_active=True)
        AlertFactory(node=node, is_active=True)
        AlertFactory(node=node, is_active=False)

        response = api_client.get('/api/telemetry/averages/')
        assert response.status_code == 200
        data = response.json()
        assert data['active_alerts'] == 2

    def test_counts_offline_nodes(self, api_client, db):
        from tests.factories import NodeFactory
        NodeFactory(is_online=True)
        NodeFactory(is_online=False)

        response = api_client.get('/api/telemetry/averages/')
        data = response.json()
        assert data['total_nodes'] == 2
        assert data['online_nodes'] == 1
        assert data['offline_nodes'] == 1


class TestIT17LatestTelemetryEndpoint:
    def test_returns_per_node_latest(self, api_client, db):
        from tests.factories import NodeFactory, TelemetryFactory
        node = NodeFactory()
        TelemetryFactory(node=node, temperature=25.0)
        TelemetryFactory(node=node, temperature=30.0)

        response = api_client.get('/api/telemetry/latest/')
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]['temperature'] == 30.0

    def test_includes_node_info(self, api_client, db):
        from tests.factories import NodeFactory, TelemetryFactory
        node = NodeFactory(node_id='test-001', name='Test')
        TelemetryFactory(node=node, temperature=25.0)

        response = api_client.get('/api/telemetry/latest/')
        data = response.json()
        assert data[0]['node_id'] == 'test-001'
        assert data[0]['node_name'] == 'Test'
        assert data[0]['is_online'] is True

    def test_empty_when_no_telemetry(self, api_client, db):
        from tests.factories import NodeFactory
        NodeFactory()

        response = api_client.get('/api/telemetry/latest/')
        assert response.status_code == 200
        assert response.json() == []


class TestIT18ActiveAlertsEndpoint:
    def test_returns_only_active_alerts(self, api_client, db):
        from tests.factories import NodeFactory, AlertFactory
        node = NodeFactory()
        AlertFactory(node=node, is_active=True, alert_type='temperature')
        AlertFactory(node=node, is_active=False, alert_type='gas')

        response = api_client.get('/api/telemetry/active-alerts/')
        assert response.status_code == 200
        data = response.json()
        assert len(data['alerts']) == 1
        assert data['alerts'][0]['is_active'] is True

    def test_returns_recent_first(self, api_client, db):
        from tests.factories import NodeFactory, AlertFactory
        node = NodeFactory()
        a1 = AlertFactory(node=node, is_active=True)
        a2 = AlertFactory(node=node, is_active=True)

        response = api_client.get('/api/telemetry/active-alerts/')
        data = response.json()
        timestamps = [a['created_at'] for a in data['alerts']]
        assert timestamps == sorted(timestamps, reverse=True)

    def test_empty_when_no_active_alerts(self, api_client, db):
        from tests.factories import NodeFactory, AlertFactory
        node = NodeFactory()
        AlertFactory(node=node, is_active=False)

        response = api_client.get('/api/telemetry/active-alerts/')
        assert response.status_code == 200
        assert response.json()['alerts'] == []


class TestIT19HistoricalAlertsEndpoint:
    def test_supports_node_filter(self, api_client, db):
        from tests.factories import NodeFactory, AlertFactory
        node1 = NodeFactory(node_id='node-a')
        node2 = NodeFactory(node_id='node-b')
        AlertFactory(node=node1, is_active=False)
        AlertFactory(node=node2, is_active=False)

        response = api_client.get('/api/telemetry/alerts/historical/?node_id=node-a')
        assert response.status_code == 200
        data = response.json()
        assert data['count'] == 1

    def test_supports_type_filter(self, api_client, db):
        from tests.factories import NodeFactory, AlertFactory
        node = NodeFactory()
        AlertFactory(node=node, alert_type='temperature', is_active=False)
        AlertFactory(node=node, alert_type='gas', is_active=False)

        response = api_client.get('/api/telemetry/alerts/historical/?type=gas')
        assert response.status_code == 200
        data = response.json()
        assert data['count'] == 1

    def test_supports_days_filter(self, api_client, db):
        from tests.factories import NodeFactory, AlertFactory
        from datetime import timedelta
        node = NodeFactory()
        AlertFactory(node=node, is_active=False)
        old_alert = AlertFactory(node=node, is_active=False)
        Alert.objects.filter(pk=old_alert.pk).update(
            created_at=timezone.now() - timedelta(days=60)
        )

        response = api_client.get('/api/telemetry/alerts/historical/?days=7')
        assert response.status_code == 200
        data = response.json()
        assert data['count'] == 1

    def test_returns_paginated_response(self, api_client, db):
        from tests.factories import NodeFactory, AlertFactory
        node = NodeFactory()
        for _ in range(3):
            AlertFactory(node=node, is_active=False)

        response = api_client.get('/api/telemetry/alerts/historical/')
        assert response.status_code == 200
        data = response.json()
        assert 'results' in data
        assert 'count' in data
        assert data['count'] == 3
