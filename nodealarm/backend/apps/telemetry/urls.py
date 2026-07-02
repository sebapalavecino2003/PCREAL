from django.urls import path
from . import views

urlpatterns = [
    path('latest/', views.LatestTelemetryView.as_view(), name='telemetry-latest'),
    path('historical/', views.HistoricalTelemetryView.as_view(), name='telemetry-historical'),
    path('averages/', views.AveragesView.as_view(), name='telemetry-averages'),
    path('active-alerts/', views.ActiveAlertsView.as_view(), name='telemetry-active-alerts'),
    path('alerts/historical/', views.HistoricalAlertsView.as_view(), name='telemetry-alerts-historical'),
]
