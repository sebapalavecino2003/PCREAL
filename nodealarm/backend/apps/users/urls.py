from django.urls import path
from . import views

urlpatterns = [
    path('', views.UserListCreateView.as_view(), name='users-list-create'),
    path('<int:user_id>/', views.UserDeleteView.as_view(), name='users-delete'),
    path('<int:user_id>/role/', views.UserRoleChangeView.as_view(), name='users-role-change'),
]
