from django.urls import path
from . import views

app_name = 'academico'

urlpatterns = [
    path('cursos/', views.lista_cursos, name='lista_cursos'),
    path('cursos/<int:curso_id>/criterios/', views.gestionar_criterios, name='gestionar_criterios'),
    path('cursos/<int:curso_id>/notas/', views.registro_notas, name='registro_notas'),
]