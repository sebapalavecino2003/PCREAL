from datetime import timedelta

from django.db.models import Avg, OuterRef, Subquery
from django.utils import timezone
from rest_framework import serializers, views
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from apps.nodes.models import Node
from apps.telemetry.models import Telemetry
from apps.alerts.models import Alert
from rest_framework.pagination import PageNumberPagination


class LatestTelemetrySerializer(serializers.ModelSerializer):
    node_id = serializers.CharField(source='node.node_id')
    node_name = serializers.CharField(source='node.name')
    is_online = serializers.BooleanField(source='node.is_online')

    class Meta:
        model = Telemetry
        fields = [
            'node_id', 'node_name', 'is_online',
            'temperature', 'humidity', 'gas', 'flame', 'timestamp'
        ]


class HistoricalTelemetrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Telemetry
        fields = ['timestamp', 'temperature', 'humidity', 'gas', 'flame']


class AveragesSerializer(serializers.Serializer):
    avg_temperature = serializers.FloatField()
    avg_humidity = serializers.FloatField()
    total_nodes = serializers.IntegerField()
    online_nodes = serializers.IntegerField()
    offline_nodes = serializers.IntegerField()
    active_alerts = serializers.IntegerField()


class LatestTelemetryView(views.APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        latest_per_node = Telemetry.objects.filter(
            node=OuterRef('pk')
        ).order_by('-timestamp')

        nodes = Node.objects.annotate(
            latest_id=Subquery(latest_per_node.values('id')[:1])
        ).filter(latest_id__isnull=False)

        telemetries = Telemetry.objects.filter(
            id__in=Subquery(nodes.values('latest_id'))
        ).select_related('node').order_by('node__node_id')

        serializer = LatestTelemetrySerializer(telemetries, many=True)
        return Response(serializer.data)


class HistoricalTelemetryView(views.APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        node_id = request.query_params.get('node_id')
        hours = int(request.query_params.get('hours', 24))

        qs = Telemetry.objects.select_related('node')
        if node_id:
            qs = qs.filter(node__node_id=node_id)
        qs = qs.filter(timestamp__gte=timezone.now() - timedelta(hours=hours))
        qs = qs.order_by('timestamp')[:10000]

        serializer = HistoricalTelemetrySerializer(qs, many=True)
        return Response(serializer.data)


class AveragesView(views.APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        total = Node.objects.count()
        online = Node.objects.filter(is_online=True).count()
        offline = total - online

        latest_per_node = Telemetry.objects.filter(
            node=OuterRef('pk')
        ).order_by('-timestamp')
        nodes_with_data = Node.objects.annotate(
            latest_id=Subquery(latest_per_node.values('id')[:1])
        ).filter(latest_id__isnull=False)

        latest_telemetries = Telemetry.objects.filter(
            id__in=Subquery(nodes_with_data.values('latest_id'))
        )

        agg = latest_telemetries.aggregate(
            avg_temperature=Avg('temperature'),
            avg_humidity=Avg('humidity'),
        )

        data = {
            'avg_temperature': round(agg['avg_temperature'] or 0, 1),
            'avg_humidity': round(agg['avg_humidity'] or 0, 1),
            'total_nodes': total,
            'online_nodes': online,
            'offline_nodes': offline,
            'active_alerts': Alert.objects.filter(is_active=True).count(),
        }
        serializer = AveragesSerializer(data)
        return Response(serializer.data)


class AlertSerializer(serializers.ModelSerializer):
    node_name = serializers.CharField(source='node.name')
    type = serializers.CharField(source='alert_type')
    level = serializers.CharField(source='severity')

    class Meta:
        model = Alert
        fields = ['id', 'node_name', 'type', 'level', 'value', 'message',
                  'is_active', 'created_at', 'resolved_at']


class ActiveAlertsView(views.APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        alerts = Alert.objects.filter(is_active=True).select_related('node').order_by('-created_at')[:50]
        serializer = AlertSerializer(alerts, many=True)
        return Response({'alerts': serializer.data})


class HistoricalAlertsView(views.APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        qs = Alert.objects.select_related('node').order_by('-created_at')

        node_id = request.query_params.get('node_id')
        if node_id:
            qs = qs.filter(node__node_id=node_id)

        alert_type = request.query_params.get('type')
        if alert_type:
            qs = qs.filter(alert_type=alert_type)

        days = int(request.query_params.get('days', 30))
        qs = qs.filter(created_at__gte=timezone.now() - timedelta(days=days))

        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = AlertSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
