from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class OrdenReparacion(models.Model):
    TIPO_SERVICIO_CHOICES = [
        ('Presupuesto', 'Presupuesto'),
        ('Reparacion Directa', 'Reparación Directa'),
        ('Mantenimiento', 'Mantenimiento'),
        ('Limpieza', 'Limpieza'),
    ]

    ESTADO_CHOICES = [
        ('Recibido', 'Recibido'),
        ('En Reparacion', 'En Reparacion'),
        ('Terminado', 'Terminado'),
    ]

    fecha_ingreso = models.DateTimeField(auto_now_add=True)
    cliente_nombre = models.CharField(max_length=200)
    cliente_telefono = models.CharField(max_length=50)
    cliente_telefono_alt = models.CharField(max_length=50, blank=True, default='')
    cliente_email = models.EmailField(max_length=200)

    local_nombre = models.CharField(max_length=200)
    local_direccion = models.CharField(max_length=300)
    local_contacto = models.CharField(max_length=200)

    receptor_nombre = models.CharField(max_length=200)

    dispositivo_tipo = models.CharField(max_length=200)
    dispositivo_marca = models.CharField(max_length=200)
    dispositivo_modelo = models.CharField(max_length=200)
    numero_serie_imei = models.CharField(max_length=200)

    estado_estetico = models.TextField(blank=True, default='')
    accesorios_incluidos = models.TextField(blank=True, default='')

    observaciones = models.TextField(blank=True, default='')
    tipo_servicio = models.CharField(
        max_length=50,
        choices=TIPO_SERVICIO_CHOICES,
        default='Presupuesto',
    )

    clausula_abandono = models.TextField(
        blank=True, default=''
    )

    estado = models.CharField(
        max_length=50,
        choices=ESTADO_CHOICES,
        default='Recibido',
    )

    firma = models.TextField(blank=True, default='')
    tecnico_notas = models.TextField(blank=True, default='')

    def __str__(self):
        return f"#{self.id} - {self.cliente_nombre} - {self.dispositivo_marca} {self.dispositivo_modelo}"


class Perfil(models.Model):
    ROL_CHOICES = [
        ('recepcion', 'Recepción'),
        ('tecnico', 'Técnico'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    rol = models.CharField(max_length=20, choices=ROL_CHOICES)

    def __str__(self):
        return f"{self.user.username} - {self.get_rol_display()}"


@receiver(post_save, sender=User)
def crear_perfil(sender, instance, created, **kwargs):
    if created:
        Perfil.objects.create(user=instance, rol='recepcion')
