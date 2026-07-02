from rest_framework import serializers
from apps.logs.models import Log


class LogSerializer(serializers.ModelSerializer):
    class Meta:
        model = Log
        fields = ['id', 'event_type', 'description', 'user', 'node', 'created_at']
