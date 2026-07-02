from rest_framework.permissions import BasePermission


class EsRecepcion(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.perfil.rol == 'recepcion'


class EsTecnico(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.perfil.rol == 'tecnico'
