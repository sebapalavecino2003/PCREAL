from django.contrib.auth.models import User
from rest_framework import views, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.users.models import Profile
from apps.logs.models import Log
from .serializers import UserSerializer, UserCreateSerializer


class UserListCreateView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        users = User.objects.select_related('profile').order_by('username')
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    def post(self, request):
        if request.user.profile.role != 'admin':
            return Response(
                {'error': 'Solo administradores pueden crear usuarios'},
                status=403,
            )

        ser = UserCreateSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        user = User.objects.create_user(
            username=ser.validated_data['username'],
            password=ser.validated_data['password'],
        )
        Profile.objects.create(user=user, role=ser.validated_data['role'])

        Log.objects.create(
            event_type='user_created',
            description=f'Usuario {user.username} creado con rol {ser.validated_data["role"]}',
            user=request.user,
        )

        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class UserDeleteView(views.APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, user_id):
        if request.user.profile.role != 'admin':
            return Response(
                {'error': 'Solo administradores pueden eliminar usuarios'},
                status=403,
            )

        try:
            user = User.objects.get(id=user_id)
            username = user.username
            user.delete()
            Log.objects.create(
                event_type='user_deleted',
                description=f'Usuario {username} eliminado',
                user=request.user,
            )
            return Response(status=status.HTTP_204_NO_CONTENT)
        except User.DoesNotExist:
            return Response({'error': 'Usuario no encontrado'}, status=404)


class UserRoleChangeView(views.APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, user_id):
        if request.user.profile.role != 'admin':
            return Response(
                {'error': 'Solo administradores pueden cambiar roles'},
                status=403,
            )

        try:
            profile = Profile.objects.get(user__id=user_id)
            role = request.data.get('role')
            if role not in ['admin', 'operator']:
                return Response({'error': 'Rol inv\u00e1lido'}, status=400)

            profile.role = role
            profile.save(update_fields=['role'])

            Log.objects.create(
                event_type='user_role_changed',
                description=f'Rol de {profile.user.username} cambiado a {role}',
                user=request.user,
            )

            return Response(UserSerializer(profile.user).data)
        except Profile.DoesNotExist:
            return Response({'error': 'Usuario no encontrado'}, status=404)
