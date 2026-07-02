from unittest.mock import patch

import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from apps.users.models import Profile
from apps.nodes.models import Node
from apps.thresholds.models import Threshold


@pytest.fixture(autouse=True)
def mock_signal():
    with patch('signal.signal'):
        yield


@pytest.fixture(autouse=True)
def mock_mqtt_publish():
    with patch('paho.mqtt.publish.single'):
        yield


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user(db):
    user = User.objects.create_user(username='admin', password='admin123')
    Profile.objects.create(user=user, role='admin')
    return user


@pytest.fixture
def operator_user(db):
    user = User.objects.create_user(username='operador', password='operador123')
    Profile.objects.create(user=user, role='operator')
    return user


@pytest.fixture
def authenticated_admin_client(api_client, admin_user):
    api_client.force_authenticate(user=admin_user)
    return api_client


@pytest.fixture
def authenticated_operator_client(api_client, operator_user):
    api_client.force_authenticate(user=operator_user)
    return api_client


@pytest.fixture
def sample_node(db):
    node = Node.objects.create(
        node_id='esp32-test-001',
        name='Test Node',
        is_online=True,
    )
    Threshold.objects.get_or_create(node=node)
    return node


@pytest.fixture
def mqtt_command(db):
    from apps.mqtt.management.commands.mqtt_listener import Command
    cmd = Command()
    cmd.stdout = type('FakeStdout', (), {
        'write': lambda self, msg: None,
        'style': type('FakeStyle', (), {
            'SUCCESS': lambda self, msg: msg,
            'WARNING': lambda self, msg: msg,
            'ERROR': lambda self, msg: msg,
        })(),
    })()
    return cmd
