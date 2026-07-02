from django.contrib.auth.models import User
from rest_framework import serializers
from .models import OrdenReparacion


TRANSICIONES = {
    'Recibido': [
        {'action': 'iniciar_reparacion', 'label': 'Iniciar Reparación', 'next_estado': 'En Reparacion', 'requires_notas': False},
    ],
    'En Reparacion': [
        {'action': 'finalizar', 'label': 'Finalizar', 'next_estado': 'Terminado', 'requires_notas': True},
    ],
    'Terminado': [],
}


def validar_transicion(estado_actual, nuevo_estado):
    if estado_actual not in TRANSICIONES:
        return False
    return any(t['next_estado'] == nuevo_estado for t in TRANSICIONES[estado_actual])


class OrdenReparacionSerializer(serializers.ModelSerializer):
    available_actions = serializers.SerializerMethodField()

    class Meta:
        model = OrdenReparacion
        fields = '__all__'
        read_only_fields = ['id', 'fecha_ingreso', 'available_actions']

    def get_available_actions(self, obj):
        return TRANSICIONES.get(obj.estado, [])

    def validate(self, data):
        if self.instance and 'estado' in data:
            if not validar_transicion(self.instance.estado, data['estado']):
                raise serializers.ValidationError(
                    f"Transición inválida: de '{self.instance.estado}' a '{data['estado']}'"
                )
        return data


class UserSerializer(serializers.ModelSerializer):
    rol = serializers.CharField(source='perfil.rol', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'rol']


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()
