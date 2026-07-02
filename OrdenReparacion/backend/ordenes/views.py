from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework import mixins, viewsets, status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from .models import OrdenReparacion
from .serializers import OrdenReparacionSerializer, UserSerializer, LoginSerializer
from .permissions import EsRecepcion, EsTecnico


CLAUSULA_ABANDONO = (
    "El equipo no retirado dentro de los 60 días corridos contados desde la fecha de ingreso, "
    "más el tiempo de demora por falta de respuesta del cliente ante la comunicación del técnico, "
    "podrá ser considerado en abandono. Transcurrido dicho plazo, el taller podrá disponer del "
    "equipo sin responsabilidad alguna para el cliente, de acuerdo a la legislación vigente "
    "(Art. 1964 CCCN y normas concordantes)."
)


@api_view(['GET'])
@permission_classes([AllowAny])
def config(request):
    return Response({
        'clausula_abandono': CLAUSULA_ABANDONO,
        'tipo_servicio_choices': OrdenReparacion.TIPO_SERVICIO_CHOICES,
        'estado_choices': OrdenReparacion.ESTADO_CHOICES,
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = authenticate(
        username=serializer.validated_data['username'],
        password=serializer.validated_data['password'],
    )
    if user is None:
        return Response({'error': 'Credenciales inválidas'}, status=status.HTTP_401_UNAUTHORIZED)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({
        'token': token.key,
        'user': UserSerializer(user).data,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    request.auth.delete()
    return Response({'ok': True})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    return Response(UserSerializer(request.user).data)


class RecepcionViewSet(mixins.ListModelMixin,
                       mixins.CreateModelMixin,
                       viewsets.GenericViewSet):
    queryset = OrdenReparacion.objects.all().order_by('-fecha_ingreso')
    serializer_class = OrdenReparacionSerializer
    permission_classes = [IsAuthenticated, EsRecepcion]

    def perform_create(self, serializer):
        serializer.save(clausula_abandono=CLAUSULA_ABANDONO)


class TecnicoViewSet(mixins.ListModelMixin,
                     mixins.UpdateModelMixin,
                     viewsets.GenericViewSet):
    queryset = OrdenReparacion.objects.all().order_by('-fecha_ingreso')
    serializer_class = OrdenReparacionSerializer
    permission_classes = [IsAuthenticated, EsTecnico]
