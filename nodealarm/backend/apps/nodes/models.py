from django.db import models


class Node(models.Model):
    node_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=100, default='')
    is_online = models.BooleanField(default=False)
    last_seen = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name or self.node_id
