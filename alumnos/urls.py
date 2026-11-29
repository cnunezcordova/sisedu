from django.urls import path
from . import views

app_name = 'alumnos'

urlpatterns = [
    # Alumnos
    path('', views.AlumnoListView.as_view(), name='lista_alumnos'),
    path('nuevo/', views.AlumnoCreateView.as_view(), name='crear_alumno'),
    path('<int:pk>/editar/', views.AlumnoUpdateView.as_view(), name='editar_alumno'),
    
    # Apoderados
    path('apoderados/nuevo/', views.ApoderadoCreateView.as_view(), name='crear_apoderado'),
    
    # Matrículas
    path('matriculas/', views.lista_matriculas, name='lista_matriculas'),
    path('matriculas/nueva/', views.registrar_matricula, name='registrar_matricula'),
]