from django.db import models


class Telemetry(models.Model):
    node = models.ForeignKey('nodes.Node', on_delete=models.CASCADE)
    temperature = models.FloatField(null=True, blank=True)
    humidity = models.FloatField(null=True, blank=True)
    gas = models.FloatField(null=True, blank=True)
    flame = models.BooleanField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name_plural = 'Telemetry'
        ordering = ['-timestamp']

    def __str__(self):
        return f'Telemetry #{self.id} @ {self.timestamp}'
