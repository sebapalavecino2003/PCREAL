from rest_framework import views
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from apps.logs.models import Log
from .serializers import LogSerializer


class LogPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 200


class LogListView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Log.objects.all().order_by('-created_at')

        event_type = request.query_params.get('event_type')
        if event_type:
            qs = qs.filter(event_type=event_type)

        user_id = request.query_params.get('user')
        if user_id:
            qs = qs.filter(user__id=user_id)

        node_id = request.query_params.get('node')
        if node_id:
            qs = qs.filter(node__node_id=node_id)

        date_from = request.query_params.get('date_from')
        if date_from:
            qs = qs.filter(created_at__gte=date_from)

        date_to = request.query_params.get('date_to')
        if date_to:
            qs = qs.filter(created_at__lte=date_to)

        paginator = LogPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = LogSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
