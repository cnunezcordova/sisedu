from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView
from django.db import transaction
from django.utils import timezone

from .models import Alumno, Apoderado
from .forms import AlumnoForm, ApoderadoForm, MatriculaForm
from academico.models import AnioAcademico, Matricula

from finanzas.services import generar_cronograma_pagos

# --- GESTIÓN DE ALUMNOS (CBV) ---

class AlumnoListView(LoginRequiredMixin, ListView):
    model = Alumno
    template_name = 'alumnos/alumno_list.html'
    context_object_name = 'alumnos'
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset().order_by('apellidop', 'apellidom', 'nombres')
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                apellido_paterno__icontains=q
            ) | queryset.filter(
                numero_documento__icontains=q
            ) | queryset.filter(
                codigo_estudiante__icontains=q
            )
        return queryset


class AlumnoCreateView(LoginRequiredMixin, CreateView):
    model = Alumno
    form_class = AlumnoForm
    template_name = 'alumnos/alumno_form.html'
    success_url = reverse_lazy('alumnos:lista_alumnos')

    def form_valid(self, form):
        messages.success(self.request, "Estudiante registrado correctamente.")
        return super().form_valid(form)


class AlumnoUpdateView(LoginRequiredMixin, UpdateView):
    model = Alumno
    form_class = AlumnoForm
    template_name = 'alumnos/alumno_form.html'
    success_url = reverse_lazy('alumnos:lista_alumnos')

    def form_valid(self, form):
        messages.success(self.request, "Datos del estudiante actualizados.")
        return super().form_valid(form)


# --- GESTIÓN DE APODERADOS (CBV) ---

class ApoderadoCreateView(LoginRequiredMixin, CreateView):
    model = Apoderado
    form_class = ApoderadoForm
    template_name = 'alumnos/apoderado_form.html'
    success_url = reverse_lazy('alumnos:registrar_matricula')

    def form_valid(self, form):
        messages.success(self.request, "Apoderado registrado. Ya puedes seleccionarlo en la matrícula.")
        return super().form_valid(form)


# --- PROCESO DE MATRÍCULA (FBV con Transacción Atómica) ---

@login_required
def lista_matriculas(request):
    anio_actual = AnioAcademico.objects.filter(estado="ACTIVO").first()
    matriculas = Matricula.objects.none()
    if anio_actual:
        matriculas = Matricula.objects.filter(
            nivelgrado__anioacademico=anio_actual
        ).select_related('alumno', 'nivelgrado', 'responsable_apoderado').order_by('nivelgrado', 'alumno__apellidop')

    return render(request, 'alumnos/matricula_list.html', {
        'matriculas': matriculas,
        'anio_actual': anio_actual,
    })


@login_required
@transaction.atomic
def registrar_matricula(request):
    anio_actual = AnioAcademico.objects.filter(estado="ACTIVO").first()
    if not anio_actual:
        messages.error(request, "No existe un Año Académico activo configurado. Activa uno primero.")
        return redirect('inicio')

    if request.method == 'POST':
        form = MatriculaForm(request.POST)
        if form.is_valid():
            matricula = form.save()
            # NOTA: Aquí mismo, en el siguiente paso, conectaremos la generación
            # automática de las cuotas de pensión en finanzas.CuentaPorCobrar
            cuotas_creadas = generar_cronograma_pagos(matricula)

            if cuotas_creadas > 0:
                messages.success(
                    request, 
                    f"Matrícula registrada para {matricula.alumno}. Se generaron {cuotas_creadas} obligaciones de pago."
                )
            else:
                messages.warning(
                    request, 
                    f"Matrícula registrada para {matricula.alumno}, pero no se encontraron tarifas configuradas para este nivel."
                )
            return redirect('alumnos:lista_matriculas')
    else:
        form = MatriculaForm(initial={'fecha_matricula': timezone.now().date()})

    return render(request, 'alumnos/matricula_form.html', {
        'form': form,
        'anio_actual': anio_actual,
    })

# Create your views here.
