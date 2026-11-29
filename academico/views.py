from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import AnioAcademico

@login_required
def inicio(request):
    anio_actual = AnioAcademico.objects.filter(anio=2026).first()
    return render(request, 'inicio.html', {
        'anio_actual': anio_actual
    })