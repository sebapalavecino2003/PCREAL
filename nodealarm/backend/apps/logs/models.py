from django.contrib.auth.models import User
from django.db import models


class Log(models.Model):
    event_type = models.CharField(max_length=50)
    description = models.TextField()
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    node = models.ForeignKey('nodes.Node', null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.event_type} @ {self.created_at}'
