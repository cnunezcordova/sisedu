from django.urls import path
from . import views

app_name = 'finanzas'

urlpatterns = [
    path('matricula/<int:matricula_id>/', views.estado_cuenta_matricula, name='estado_cuenta'),
    path('matricula/<int:matricula_id>/cobrar', views.registrar_pago, name='registrar_pago'),
]