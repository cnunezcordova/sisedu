from django.urls import path
from . import views

app_name = 'academico'

urlpatterns = [
    path('cursos/', views.lista_cursos, name='lista_cursos'),
    path('cursos/<int:curso_id>/criterios/', views.gestionar_criterios, name='gestionar_criterios'),
    path('cursos/<int:curso_id>/notas/', views.registro_notas, name='registro_notas'),
    # Nuevas rutas para Excel
    path('cursos/<int:curso_id>/notas/plantilla/', views.descargar_plantilla_notas, name='descargar_plantilla_notas'),
    path('cursos/<int:curso_id>/notas/subir/', views.subir_notas_excel, name='subir_notas_excel'),
]