from django.db import models
from apps.nodes.models import Node


class Threshold(models.Model):
    node = models.OneToOneField(Node, on_delete=models.CASCADE, related_name='threshold')
    temperature_critical = models.FloatField(default=50.0)
    gas_warning = models.IntegerField(default=3000)
    gas_critical = models.IntegerField(default=4000)
    buzzer_enabled = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Threshold for {self.node.name or self.node.node_id}'
