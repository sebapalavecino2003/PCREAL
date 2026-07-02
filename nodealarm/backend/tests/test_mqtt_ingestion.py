import pytest
from django.utils import timezone
from apps.nodes.models import Node
from apps.telemetry.models import Telemetry
from apps.alerts.models import Alert
from apps.logs.models import Log


class TestIT01HandleTelemetryFromUnknownNode:
    def test_creates_node_and_telemetry(self, mqtt_command, db):
        payload = {'temperature': 28.5, 'humidity': 55.0, 'gas': 150, 'flame': 0}
        mqtt_command.handle_telemetry('esp32-brand-new', payload)

        node = Node.objects.get(node_id='esp32-brand-new')
        assert node.is_online is True
        assert node.last_seen is not None
        assert node.name == 'Node-esp32-br'

        telemetries = Telemetry.objects.filter(node=node)
        assert telemetries.count() == 1
        t = telemetries.first()
        assert t.temperature == 28.5
        assert t.humidity == 55.0
        assert t.gas == 150
        assert t.flame is False

    def test_creates_node_created_log(self, mqtt_command, db):
        payload = {'temperature': 25.0}
        mqtt_command.handle_telemetry('esp32-log-test', payload)

        log = Log.objects.filter(event_type='node_created').first()
        assert log is not None
        assert 'esp32-log-test' in log.description


class TestIT02HandleTelemetryFromExistingNode:
    def test_updates_last_seen_and_online(self, mqtt_command, db, sample_node):
        old_last_seen = sample_node.last_seen
        payload = {'temperature': 30.0, 'humidity': 45.0}
        mqtt_command.handle_telemetry(sample_node.node_id, payload)

        sample_node.refresh_from_db()
        assert sample_node.is_online is True
        if old_last_seen:
            assert sample_node.last_seen >= old_last_seen

    def test_creates_telemetry_record(self, mqtt_command, db, sample_node):
        payload = {'temperature': 30.0, 'humidity': 45.0, 'gas': 500, 'flame': 1}
        mqtt_command.handle_telemetry(sample_node.node_id, payload)

        telemetries = Telemetry.objects.filter(node=sample_node)
        assert telemetries.count() == 1
        t = telemetries.first()
        assert t.temperature == 30.0
        assert t.humidity == 45.0
        assert t.gas == 500
        assert t.flame is True


class TestIT03NodeComesBackOnline:
    def test_creates_online_log_when_was_offline(self, mqtt_command, db, sample_node):
        sample_node.is_online = False
        sample_node.save(update_fields=['is_online'])

        payload = {'temperature': 22.0}
        mqtt_command.handle_telemetry(sample_node.node_id, payload)

        log = Log.objects.filter(event_type='node_online', node=sample_node).first()
        assert log is not None
        assert 'conectado' in log.description

    def test_does_not_create_online_log_if_already_online(self, mqtt_command, db, sample_node):
        payload = {'temperature': 22.0}
        Log.objects.all().delete()
        mqtt_command.handle_telemetry(sample_node.node_id, payload)

        online_logs = Log.objects.filter(event_type='node_online', node=sample_node)
        assert online_logs.count() == 0


class TestIT04HandleAlertCreatesAlertAndLog:
    def test_creates_active_alert(self, mqtt_command, db, sample_node):
        payload = {
            'alert_type': 'temperature',
            'severity': 'critical',
            'value': 55.0,
            'message': 'Temperatura crítica detectada',
        }
        mqtt_command.handle_alert(sample_node.node_id, payload)

        alerts = Alert.objects.filter(node=sample_node, is_active=True)
        assert alerts.count() == 1
        alert = alerts.first()
        assert alert.alert_type == 'temperature'
        assert alert.severity == 'critical'
        assert alert.value == 55.0
        assert alert.message == 'Temperatura crítica detectada'

    def test_creates_alert_generated_log(self, mqtt_command, db, sample_node):
        payload = {
            'alert_type': 'gas',
            'severity': 'warning',
            'value': 3200,
            'message': 'Gas elevado',
        }
        mqtt_command.handle_alert(sample_node.node_id, payload)

        log = Log.objects.filter(event_type='alert_generated', node=sample_node).first()
        assert log is not None
        assert 'Gas elevado' in log.description
        assert 'warning' in log.description


class TestIT05HandleAlertResolves:
    def test_resolves_active_alert(self, mqtt_command, db, sample_node):
        from apps.alerts.models import Alert
        alert = Alert.objects.create(
            node=sample_node,
            alert_type='temperature',
            severity='critical',
            value=55.0,
            message='Test',
            is_active=True,
        )

        payload = {'alert_type': 'temperature', 'severity': 'resolved'}
        mqtt_command.handle_alert(sample_node.node_id, payload)

        alert.refresh_from_db()
        assert alert.is_active is False
        assert alert.resolved_at is not None

    def test_creates_resolved_log(self, mqtt_command, db, sample_node):
        Alert.objects.create(
            node=sample_node,
            alert_type='gas',
            severity='critical',
            value=4000,
            message='Test',
            is_active=True,
        )

        payload = {'alert_type': 'gas', 'severity': 'resolved'}
        mqtt_command.handle_alert(sample_node.node_id, payload)

        log = Log.objects.filter(event_type='alert_resolved', node=sample_node).first()
        assert log is not None
        assert 'Resuelto' in log.description


class TestIT06HandleResolveWithNoActiveAlert:
    def test_no_resolved_log_when_no_active_alert(self, mqtt_command, db, sample_node):
        payload = {'alert_type': 'flame', 'severity': 'resolved'}
        mqtt_command.handle_alert(sample_node.node_id, payload)

        resolved_log = Log.objects.filter(event_type='alert_resolved', node=sample_node)
        assert resolved_log.count() == 0

    def test_no_alert_state_change(self, mqtt_command, db, sample_node):
        payload = {'alert_type': 'flame', 'severity': 'resolved'}
        mqtt_command.handle_alert(sample_node.node_id, payload)

        alerts = Alert.objects.filter(node=sample_node, is_active=False, resolved_at__isnull=False)
        assert alerts.count() == 0
