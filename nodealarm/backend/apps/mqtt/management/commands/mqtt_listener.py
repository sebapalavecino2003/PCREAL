import json
import signal
import threading
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.conf import settings
from django.utils import timezone
from django.db import connection
import paho.mqtt.client as mqtt
from apps.nodes.models import Node
from apps.telemetry.models import Telemetry
from apps.alerts.models import Alert
from apps.logs.models import Log


class Command(BaseCommand):
    help = 'Listen for MQTT telemetry messages from ESP32 nodes'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.running = True
        self.client = None
        self.offline_timer = None
        signal.signal(signal.SIGINT, self.handle_signal)
        signal.signal(signal.SIGTERM, self.handle_signal)

    def handle_signal(self, signum, frame):
        self.stdout.write(self.style.WARNING('\nShutting down...'))
        self.running = False
        if self.client:
            self.client.disconnect()

    def handle_telemetry(self, node_id, payload):
        node, created = Node.objects.get_or_create(
            node_id=node_id,
            defaults={'name': f'Node-{node_id[:8]}'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Auto-created node: {node_id}'))
            Log.objects.create(
                event_type='node_created',
                description=f'Nodo {node_id} registrado autom\u00e1ticamente',
                node=node,
            )

        was_offline = not node.is_online
        node.is_online = True
        node.last_seen = timezone.now()
        node.save(update_fields=['is_online', 'last_seen'])
        if not created and was_offline:
            Log.objects.create(
                event_type='node_online',
                description=f'Nodo {node.name or node.node_id} conectado',
                node=node,
            )

        Telemetry.objects.create(
            node=node,
            temperature=payload.get('temperature'),
            humidity=payload.get('humidity'),
            gas=payload.get('gas'),
            flame=bool(payload.get('flame')) if payload.get('flame') is not None else None,
        )

    def handle_alert(self, node_id, payload):
        node, created = Node.objects.get_or_create(
            node_id=node_id,
            defaults={'name': f'Node-{node_id[:8]}'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Auto-created node: {node_id}'))

        severity = payload.get('severity')
        alert_type = payload.get('alert_type')
        value = payload.get('value')
        message = payload.get('message', '')

        if severity == 'resolved':
            resolved = Alert.objects.filter(
                node=node, alert_type=alert_type, is_active=True
            ).update(is_active=False, resolved_at=timezone.now())
            if resolved:
                self.stdout.write(f'Resolved alert: {node_id}/{alert_type}')
                Log.objects.create(
                    event_type='alert_resolved',
                    description=f'Resuelto: {alert_type} en {node.name or node.node_id}',
                    node=node,
                )
            else:
                self.stdout.write(self.style.WARNING(
                    f'No active alert found for {node_id}/{alert_type}'
                ))
        else:
            Alert.objects.create(
                node=node,
                alert_type=alert_type,
                severity=severity,
                value=value,
                message=message,
                is_active=True,
            )
            Log.objects.create(
                event_type='alert_generated',
                description=f'[{severity}] {alert_type}: {message}',
                node=node,
            )
            self.stdout.write(
                self.style.WARNING(f'Alert created: [{severity}] {alert_type} on {node_id}')
            )

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.stdout.write(self.style.SUCCESS(
                f'Connected to MQTT broker at {settings.MQTT_BROKER}:{settings.MQTT_PORT}'
            ))
            topic = f'{settings.MQTT_TOPIC_PREFIX}/+/telemetry'
            client.subscribe(topic)
            self.stdout.write(f'Subscribed to {topic}')

            alert_topic = f'{settings.MQTT_TOPIC_PREFIX}/+/alerts'
            client.subscribe(alert_topic)
            self.stdout.write(f'Subscribed to {alert_topic}')
        else:
            self.stdout.write(self.style.ERROR(f'Connection failed (rc={rc})'))

    def on_message(self, client, userdata, msg):
        try:
            parts = msg.topic.split('/')
            if len(parts) >= 4:
                node_id = parts[2]
            else:
                self.stdout.write(self.style.WARNING(f'Cannot parse topic: {msg.topic}'))
                return

            payload = json.loads(msg.payload.decode())
            if 'alerts' in msg.topic:
                self.handle_alert(node_id, payload)
            else:
                self.handle_telemetry(node_id, payload)

        except json.JSONDecodeError as e:
            self.stdout.write(self.style.ERROR(f'Invalid JSON: {e}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error processing message: {e}'))

    def on_disconnect(self, client, userdata, rc):
        if rc != 0 and self.running:
            self.stdout.write(self.style.WARNING(
                'Unexpected disconnect, will reconnect...'
            ))

    def start_offline_checker(self):
        def check():
            if not self.running:
                return
            try:
                cutoff = timezone.now() - timedelta(seconds=60)
                stale_nodes = Node.objects.filter(
                    is_online=True,
                    last_seen__lt=cutoff,
                )
                for node in stale_nodes:
                    node.is_online = False
                    node.save(update_fields=['is_online'])
                    Log.objects.create(
                        event_type='node_offline',
                        description=f'Nodo {node.name or node.node_id} marcado como offline',
                        node=node,
                    )
                    self.stdout.write(f'Marked offline: {node.node_id}')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Offline check error: {e}'))
            if self.running:
                self.offline_timer = threading.Timer(30.0, check)
                self.offline_timer.daemon = True
                self.offline_timer.start()

        self.offline_timer = threading.Timer(30.0, check)
        self.offline_timer.daemon = True
        self.offline_timer.start()

    def handle(self, *args, **options):
        self.client = mqtt.Client()
        self.client.username_pw_set(
            settings.MQTT_USER, settings.MQTT_PASSWORD
        )
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

        self.client.connect(
            settings.MQTT_BROKER,
            settings.MQTT_PORT,
            keepalive=60
        )

        self.start_offline_checker()
        self.client.loop_forever()
