import json
from rest_framework import views, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.conf import settings
import paho.mqtt.publish as mqtt_publish
from apps.nodes.models import Node
from apps.logs.models import Log
from apps.thresholds.models import Threshold
from .serializers import ThresholdSerializer


class ThresholdRetrieveUpdateView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, node_id):
        try:
            node = Node.objects.get(node_id=node_id)
        except Node.DoesNotExist:
            return Response({'error': 'Nodo no encontrado'}, status=404)

        threshold, _ = Threshold.objects.get_or_create(node=node)
        serializer = ThresholdSerializer(threshold)
        return Response(serializer.data)

    def put(self, request, node_id):
        try:
            node = Node.objects.get(node_id=node_id)
        except Node.DoesNotExist:
            return Response({'error': 'Nodo no encontrado'}, status=404)

        ser = ThresholdSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        threshold, _ = Threshold.objects.get_or_create(node=node)
        for field, value in ser.validated_data.items():
            setattr(threshold, field, value)
        threshold.save()

        try:
            topic = f"{settings.MQTT_TOPIC_PREFIX}/{node_id}/config"
            mqtt_publish.single(
                topic,
                payload=json.dumps(ser.validated_data),
                qos=1,
                retain=True,
                hostname=settings.MQTT_BROKER,
                port=settings.MQTT_PORT,
                auth={'username': settings.MQTT_USER, 'password': settings.MQTT_PASSWORD},
            )
        except Exception as e:
            print(f"MQTT publish error: {e}")

        Log.objects.create(
            event_type='threshold_changed',
            description=f'Umbrales actualizados para nodo {node.name or node.node_id}',
            user=request.user,
            node=node,
        )

        return Response(ThresholdSerializer(threshold).data)
