from rest_framework import serializers


class ThresholdSerializer(serializers.Serializer):
    temperature_critical = serializers.FloatField(min_value=0, max_value=100)
    gas_warning = serializers.IntegerField(min_value=0, max_value=4095)
    gas_critical = serializers.IntegerField(min_value=0, max_value=4095)
    buzzer_enabled = serializers.BooleanField()
