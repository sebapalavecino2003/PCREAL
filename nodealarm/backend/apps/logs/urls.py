from django.urls import path
from . import views

urlpatterns = [
    path('', views.LogListView.as_view(), name='logs-list'),
]
