from rest_framework import views, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.nodes.models import Node
from apps.logs.models import Log
from .serializers import NodeSerializer, NodeRegisterSerializer


class NodeListView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        nodes = Node.objects.all().order_by('node_id')
        serializer = NodeSerializer(nodes, many=True)
        return Response(serializer.data)


class NodeRegisterView(views.APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = NodeRegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)

        node_id = ser.validated_data['node_id']
        name = ser.validated_data['name']

        node, created = Node.objects.get_or_create(
            node_id=node_id,
            defaults={'name': name},
        )
        if not created:
            node.name = name
            node.save(update_fields=['name'])

        Log.objects.create(
            event_type='node_created',
            description=f'Nodo {node_id} registrado como "{name}"',
            user=request.user,
            node=node,
        )

        return Response({
            **NodeSerializer(node).data,
            'created': created,
        })


class NodeUpdateView(views.APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            node = Node.objects.get(pk=pk)
        except Node.DoesNotExist:
            return Response({'error': 'Nodo no encontrado'}, status=404)

        old_name = node.name
        allowed_fields = ['name']
        for field in allowed_fields:
            if field in request.data:
                setattr(node, field, request.data[field])
        node.save()

        if node.name != old_name:
            Log.objects.create(
                event_type='node_created',
                description=f'Nodo {node.name} renombrado a {node.name}',
                user=request.user,
                node=node,
            )

        return Response(NodeSerializer(node).data)
