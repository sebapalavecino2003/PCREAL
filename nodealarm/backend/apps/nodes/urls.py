from django.urls import path
from . import views

urlpatterns = [
    path('', views.NodeListView.as_view(), name='nodes-list'),
    path('register/', views.NodeRegisterView.as_view(), name='nodes-register'),
    path('<int:pk>/', views.NodeUpdateView.as_view(), name='nodes-update'),
]
