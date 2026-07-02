from django.db import models


class Alert(models.Model):
    node = models.ForeignKey('nodes.Node', on_delete=models.CASCADE)
    alert_type = models.CharField(
        max_length=20,
        choices=[('temperature', 'Temperatura'), ('gas', 'Gas'), ('flame', 'Llama')],
    )
    severity = models.CharField(
        max_length=20,
        choices=[('warning', 'Advertencia'), ('critical', 'Crítica')],
        default='warning',
    )
    value = models.FloatField(null=True, blank=True)
    message = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Alert #{self.id}: [{self.get_severity_display()}] {self.get_alert_type_display()}'
