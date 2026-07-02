import factory
from django.contrib.auth.models import User
from django.utils import timezone
from apps.users.models import Profile
from apps.nodes.models import Node
from apps.telemetry.models import Telemetry
from apps.alerts.models import Alert
from apps.logs.models import Log
from apps.thresholds.models import Threshold


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        skip_postgeneration_save = True

    username = factory.Sequence(lambda n: f'user{n}')
    password = factory.PostGenerationMethodCall('set_password', 'testpass123')
    is_active = True


class AdminFactory(UserFactory):
    @factory.post_generation
    def profile(obj, create, extracted, **kwargs):
        Profile.objects.get_or_create(user=obj, defaults={'role': 'admin'})


class OperatorFactory(UserFactory):
    @factory.post_generation
    def profile(obj, create, extracted, **kwargs):
        Profile.objects.get_or_create(user=obj, defaults={'role': 'operator'})


class NodeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Node

    node_id = factory.Sequence(lambda n: f'esp32-{n:04x}')
    name = factory.Sequence(lambda n: f'Node-{n}')
    is_online = True
    last_seen = factory.LazyFunction(timezone.now)


class TelemetryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Telemetry

    node = factory.SubFactory(NodeFactory)
    temperature = 25.0
    humidity = 60.0
    gas = 200.0
    flame = False


class AlertFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Alert

    node = factory.SubFactory(NodeFactory)
    alert_type = 'temperature'
    severity = 'critical'
    value = 55.0
    message = factory.Sequence(lambda n: f'Alert message {n}')
    is_active = True


class LogFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Log

    event_type = 'info'
    description = factory.Sequence(lambda n: f'Log entry {n}')
    user = factory.SubFactory(UserFactory)
    node = factory.SubFactory(NodeFactory)


class ThresholdFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Threshold

    node = factory.SubFactory(NodeFactory)
    temperature_critical = 50.0
    gas_warning = 3000
    gas_critical = 4000
    buzzer_enabled = True
