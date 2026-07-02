from django.contrib import admin
from .models import OrdenReparacion, Perfil


@admin.register(OrdenReparacion)
class OrdenReparacionAdmin(admin.ModelAdmin):
    list_display = ['id', 'cliente_nombre', 'dispositivo_marca', 'dispositivo_modelo', 'estado', 'fecha_ingreso']
    list_filter = ['estado', 'tipo_servicio']


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ['user', 'rol']
    list_filter = ['rol']
