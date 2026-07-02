from django.urls import path
from . import views

urlpatterns = [
    path('<str:node_id>/thresholds/', views.ThresholdRetrieveUpdateView.as_view(), name='node-thresholds'),
]
