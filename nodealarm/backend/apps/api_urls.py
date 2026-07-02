from django.contrib.auth import authenticate, login
from django.contrib.auth import logout as auth_logout
from django.urls import path, include
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from apps.logs.models import Log as LogModel


@api_view(['GET'])
@permission_classes([AllowAny])
def health(request):
    return Response({
        "status": "ok",
        "service": "nodealert-backend",
        "version": "1.0.0",
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(request, username=username, password=password)
    if user is not None:
        login(request, user)
        LogModel.objects.create(
            event_type='login',
            description=f'Usuario {user.username} inici\u00f3 sesi\u00f3n',
            user=user,
        )
        return Response({
            'success': True,
            'username': user.username,
            'role': user.profile.role,
        })
    return Response(
        {'success': False, 'error': 'Credenciales inv\u00e1lidas'},
        status=401,
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def logout_view(request):
    if request.user.is_authenticated:
        LogModel.objects.create(
            event_type='logout',
            description=f'Usuario {request.user.username} cerr\u00f3 sesi\u00f3n',
            user=request.user,
        )
        auth_logout(request)
    return Response({'success': True})


urlpatterns = [
    path('health/', health, name='api-health'),
    path('telemetry/', include('apps.telemetry.urls')),
    path('auth/login/', login_view, name='api-login'),
    path('auth/logout/', logout_view, name='api-logout'),
    path('users/', include('apps.users.urls')),
    path('nodes/', include('apps.nodes.urls')),
    path('nodes/', include('apps.thresholds.urls')),
    path('logs/', include('apps.logs.urls')),
]
