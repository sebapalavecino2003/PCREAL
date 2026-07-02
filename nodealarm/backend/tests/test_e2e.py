import pytest
from django.utils import timezone
from apps.nodes.models import Node
from apps.telemetry.models import Telemetry
from apps.alerts.models import Alert
from apps.logs.models import Log


class TestIT20EndToEndScenario:
    def test_full_ingestion_alert_resolve_and_query_chain(self, mqtt_command, api_client, db):
        node_id = 'e2e-test-node'

        # Step 1: Send telemetry from unknown node
        telemetry_payload = {
            'temperature': 52.0,
            'humidity': 30.0,
            'gas': 3500,
            'flame': 0,
        }
        mqtt_command.handle_telemetry(node_id, telemetry_payload)

        node = Node.objects.get(node_id=node_id)
        assert node.is_online is True
        assert Telemetry.objects.filter(node=node).count() == 1
        assert Log.objects.filter(event_type='node_created').exists()

        # Step 2: Send critical alert
        alert_payload = {
            'alert_type': 'temperature',
            'severity': 'critical',
            'value': 52.0,
            'message': 'Temperatura crítica en e2e-test-node',
        }
        mqtt_command.handle_alert(node_id, alert_payload)

        active_alerts = Alert.objects.filter(node=node, is_active=True)
        assert active_alerts.count() == 1
        assert Log.objects.filter(event_type='alert_generated', node=node).exists()

        # Step 3: Query active alerts via API
        response = api_client.get('/api/telemetry/active-alerts/')
        assert response.status_code == 200
        api_alerts = response.json()['alerts']
        assert len(api_alerts) >= 1

        # Step 4: Send resolution
        resolve_payload = {
            'alert_type': 'temperature',
            'severity': 'resolved',
        }
        mqtt_command.handle_alert(node_id, resolve_payload)

        alert = Alert.objects.get(node=node, alert_type='temperature')
        assert alert.is_active is False
        assert alert.resolved_at is not None
        assert Log.objects.filter(event_type='alert_resolved', node=node).exists()

        # Step 5: Verify API reflects resolution
        response = api_client.get('/api/telemetry/active-alerts/')
        assert response.status_code == 200
        api_alerts = response.json()['alerts']
        temperature_active = [
            a for a in api_alerts
            if a.get('type') == 'temperature' and a['is_active']
        ]
        assert len(temperature_active) == 0

        # Step 6: Verify historical alerts endpoint
        response = api_client.get(
            f'/api/telemetry/alerts/historical/?node_id={node_id}'
        )
        assert response.status_code == 200
        historical = response.json()
        assert historical['count'] >= 1

        # Step 7: Verify log trail
        logs = Log.objects.filter(node=node).order_by('created_at')
        event_types = [log.event_type for log in logs]
        assert 'node_created' in event_types
        assert 'alert_generated' in event_types
        assert 'alert_resolved' in event_types
