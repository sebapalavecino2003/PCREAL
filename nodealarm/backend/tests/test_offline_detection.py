from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone
from apps.nodes.models import Node
from apps.logs.models import Log


class FakeTimer:
    _fired = False

    def __init__(self, interval, function, *args, **kwargs):
        self.interval = interval
        self.function = function
        self.args = args
        self.kwargs = kwargs

    def start(self):
        if FakeTimer._fired:
            return
        FakeTimer._fired = True
        self.function(*self.args, **self.kwargs)

    def cancel(self):
        pass


@pytest.fixture(autouse=True)
def fake_timer():
    FakeTimer._fired = False
    with patch('threading.Timer', FakeTimer):
        yield
    FakeTimer._fired = False


class TestIT07MarkStaleNodesOffline:
    def test_marks_node_offline_when_stale(self, mqtt_command, db, sample_node):
        sample_node.last_seen = timezone.now() - timedelta(seconds=120)
        sample_node.save(update_fields=['last_seen'])

        mqtt_command.start_offline_checker()

        sample_node.refresh_from_db()
        assert sample_node.is_online is False

    def test_does_not_affect_recent_nodes(self, mqtt_command, db, sample_node):
        sample_node.last_seen = timezone.now() - timedelta(seconds=30)
        sample_node.save(update_fields=['last_seen'])

        mqtt_command.start_offline_checker()

        sample_node.refresh_from_db()
        assert sample_node.is_online is True


class TestIT08OfflineLogCreated:
    def test_creates_offline_log(self, mqtt_command, db, sample_node):
        sample_node.last_seen = timezone.now() - timedelta(seconds=120)
        sample_node.save(update_fields=['last_seen'])

        mqtt_command.start_offline_checker()

        log = Log.objects.filter(event_type='node_offline', node=sample_node).first()
        assert log is not None
        assert 'offline' in log.description

    def test_creates_one_log_per_node(self, mqtt_command, db):
        from tests.factories import NodeFactory
        node1 = NodeFactory(last_seen=timezone.now() - timedelta(seconds=120))
        node2 = NodeFactory(last_seen=timezone.now() - timedelta(seconds=120))

        mqtt_command.start_offline_checker()

        offline_logs = Log.objects.filter(event_type='node_offline')
        assert offline_logs.count() == 2


class TestIT09RecentNodesNotMarkedOffline:
    def test_no_offline_log_for_recent_node(self, mqtt_command, db, sample_node):
        sample_node.last_seen = timezone.now() - timedelta(seconds=30)
        sample_node.save(update_fields=['last_seen'])

        mqtt_command.start_offline_checker()

        log = Log.objects.filter(event_type='node_offline', node=sample_node).first()
        assert log is None

    def test_online_flag_preserved(self, mqtt_command, db, sample_node):
        sample_node.last_seen = timezone.now() - timedelta(seconds=30)
        sample_node.save(update_fields=['last_seen'])

        mqtt_command.start_offline_checker()
        sample_node.refresh_from_db()
        assert sample_node.is_online is True


class TestIT10GracefulWithNoStaleNodes:
    def test_no_errors_when_no_stale_nodes(self, mqtt_command, db, sample_node):
        sample_node.last_seen = timezone.now()
        sample_node.save(update_fields=['last_seen'])

        mqtt_command.start_offline_checker()

        assert Node.objects.filter(is_online=True).count() == 1
        assert Log.objects.filter(event_type='node_offline').count() == 0

    def test_empty_database_does_not_crash(self, mqtt_command, db):
        Node.objects.all().delete()
        mqtt_command.start_offline_checker()
