from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RecepcionViewSet, TecnicoViewSet, config, login_view, logout_view, me

router = DefaultRouter()
router.register(r'recepcion', RecepcionViewSet, basename='recepcion')
router.register(r'tecnicos', TecnicoViewSet, basename='tecnicos')

urlpatterns = [
    path('config/', config, name='config'),
    path('auth/login/', login_view, name='login'),
    path('auth/logout/', logout_view, name='logout'),
    path('auth/me/', me, name='me'),
    path('', include(router.urls)),
]
