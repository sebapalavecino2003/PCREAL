from rest_framework import serializers
from apps.nodes.models import Node


class NodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Node
        fields = ['id', 'node_id', 'name', 'is_online', 'last_seen', 'created_at']


class NodeRegisterSerializer(serializers.Serializer):
    node_id = serializers.CharField(max_length=64)
    name = serializers.CharField(max_length=100, default='', allow_blank=True)
