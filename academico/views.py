from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction

from .models import (
    AnioAcademico, Periodo, Curso, Matricula, CurriculaCompetencia, 
    CriterioEvaluacion, CriterioCompetencia, NotaDetalle, CalificacionCompetencia
)
from .forms import CriterioEvaluacionForm


def _convertir_a_literal(nota):
    """Convierte escala vigesimal (0-20) a escala literal CNEB (AD, A, B, C)."""
    if nota is None:
        return ''
    if nota >= 18:
        return 'AD'
    elif nota >= 14:
        return 'A'
    elif nota >= 11:
        return 'B'
    return 'C'

def _obtener_periodos_y_seleccionado(request, anioacademico):
    periodos = list(Periodo.objects.filter(anioacademico=anioacademico).order_by('numero'))
    periodo_id = request.GET.get('periodo')
    periodo_actual = None

    if periodos:
        if periodo_id and periodo_id.isdigit():
            periodo_actual = next((p for p in periodos if p.id == int(periodo_id)), None)
        if not periodo_actual:
            # Por defecto, selecciona el primer periodo ABIERTO, o el primero de la lista
            periodo_actual = next((p for p in periodos if p.estado == Periodo.Estado.ABIERTO), periodos[0])
    return periodos, periodo_actual


@login_required
def inicio(request):
    anio_actual = AnioAcademico.objects.filter(estado="ACTIVO").first()
    return render(request, 'inicio.html', {
        'anio_actual': anio_actual
    })

@login_required
def lista_cursos(request):
    anio_actual = AnioAcademico.objects.filter(estado=AnioAcademico.Estado.ACTIVO).first()
    cursos = Curso.objects.none()
    if anio_actual:
        cursos = Curso.objects.filter(
            nivelgrado__anioacademico=anio_actual
        ).select_related(
            'nivelgrado', 'profesor_personal', 'curriculacurso'
        ).order_by('nivelgrado__nivel', 'nivelgrado__grado', 'nombre')

    return render(request, 'academico/curso_list.html', {
        'cursos': cursos,
        'anio_actual': anio_actual,
    })


@login_required
@transaction.atomic
def gestionar_criterios(request, curso_id):
    curso = get_object_or_404(
        Curso.objects.select_related('nivelgrado', 'curriculacurso'),
        id=curso_id
    )
    anio = curso.nivelgrado.anioacademico
    periodos, periodo_actual = _obtener_periodos_y_seleccionado(request, anio)

    if not periodo_actual:
        messages.warning(request, "No hay periodos (bimestres/trimestres) configurados para este año académico.")
        return redirect('academico:lista_cursos')

    if request.method == 'POST':
        if periodo_actual.estado == Periodo.Estado.CERRADO:
            messages.error(request, f"El periodo {periodo_actual.nombre} está cerrado y no admite nuevos criterios.")
            return redirect(f"{request.path}?periodo={periodo_actual.id}")
        
        form = CriterioEvaluacionForm(request.POST, curso=curso)
        if form.is_valid():
            criterio = form.save(commit=False)
            criterio.curso = curso
            criterio.save()

            competencias = form.cleaned_data['competencias']
            peso = form.cleaned_data['peso_inicial']

            vinculos = [
                CriterioCompetencia(
                    criterioevaluacion=criterio,
                    curriculacompetencia=comp,
                    peso=peso
                )
                for comp in competencias
            ]
            CriterioCompetencia.objects.bulk_create(vinculos)

            messages.success(request, f"Criterio '{criterio.nombre}' creado y vinculado a {len(vinculos)} competencia(s).")
            return redirect(f"{request.path}?periodo={criterio.periodo}")
    else:
        form = CriterioEvaluacionForm(curso=curso, initial={'periodo': periodo_actual})

    criterios = CriterioEvaluacion.objects.filter(
        curso=curso, periodo=periodo_actual
    ).prefetch_related('criteriocompetencia_set__curriculacompetencia').order_by('id')

    return render(request, 'academico/criterio_list.html', {
        'curso': curso,
        'form': form,
        'criterios': criterios,
        'periodos' : periodos,
        'periodo_actual': periodo_actual,
    })


@login_required
@transaction.atomic
def registro_notas(request, curso_id):
    curso = get_object_or_404(
        Curso.objects.select_related('nivelgrado', 'curriculacurso'),
        id=curso_id
    )
    anio = curso.nivelgrado.anioacademico
    periodos, periodo_actual = _obtener_periodos_y_seleccionado(request, anio)

    if not periodo_actual:
        messages.warning(request, "No hay periodos configurados para este año académico.")
        return redirect('academico:lista_cursos')

    # 1. Alumnos matriculados en ese grado/sección
    matriculas = list(
        Matricula.objects.filter(
            nivelgrado=curso.nivelgrado
        ).select_related('alumno').order_by('alumno__apellidop', 'alumno__apellidom', 'alumno__nombres')
    )

    # 2. Competencias del curso y columnas de evaluación (CriterioCompetencia) del periodo
    competencias = list(
        CurriculaCompetencia.objects.filter(
            curriculacurso=curso.curriculacurso
        ).order_by('numero')
    )

    columnas_cc = list(
        CriterioCompetencia.objects.filter(
            criterioevaluacion__curso=curso,
            criterioevaluacion__periodo=periodo_actual
        ).select_related('criterioevaluacion', 'curriculacompetencia').order_by(
            'curriculacompetencia__numero', 'criterioevaluacion__id'
        )
    )

    # 3. Guardar notas enviadas desde la matriz
    if request.method == 'POST':
        if periodo_actual.estado == Periodo.Estado.CERRADO:
            messages.error(request, f"El periodo {periodo_actual.nombre} está cerrado. No se pueden modificar calificaciones.")
            return redirect(f"{request.path}?periodo={periodo_actual.id}")
        
        for mat in matriculas:
            for cc in columnas_cc:
                input_name = f"nota_{mat.id}_{cc.id}"
                valor_str = request.POST.get(input_name, '').strip()

                if valor_str != '':
                    try:
                        valor_num = float(valor_str)
                        if 0 <= valor_num <= 20:
                            NotaDetalle.objects.update_or_create(
                                alumno_matricula=mat,
                                criteriocompetencia=cc,
                                defaults={
                                    'nota_decimal': valor_num,
                                    'nota_literal': _convertir_a_literal(valor_num),
                                }
                            )
                    except ValueError:
                        pass

            # Recalcular promedio ponderado por cada competencia para este alumno
            for comp in competencias:
                ccs_comp = [c for c in columnas_cc if c.curriculacompetencia_id == comp.id]
                if not ccs_comp:
                    continue

                notas_alumno = NotaDetalle.objects.filter(
                    alumno_matricula=mat,
                    criteriocompetencia__in=ccs_comp,
                    nota_decimal__isnull=False
                ).select_related('criteriocompetencia')

                suma_ponderada = 0.0
                suma_pesos = 0.0
                for nd in notas_alumno:
                    peso = nd.criteriocompetencia.peso or 1.0
                    suma_ponderada += nd.nota_decimal * peso
                    suma_pesos += peso

                if suma_pesos > 0:
                    promedio = round(suma_ponderada / suma_pesos, 2)
                    CalificacionCompetencia.objects.update_or_create(
                        alumno_matricula=mat,
                        curso=curso,
                        curriculacompetencia=comp,
                        periodo=periodo_actual,
                        defaults={
                            'promedio_numerico': promedio,
                            'calificacion_literal': _convertir_a_literal(promedio),
                            'es_manual': False,
                        }
                    )

        messages.success(request, f"Calificaciones del periodo {periodo_actual} guardadas y consolidadas.")
        return redirect(f"{request.path}?periodo={periodo_actual}")

    # 4. Preparar matriz en memoria para dibujar la tabla HTML limpiamente
    notas_existentes = {
        (nd.alumno_matricula_id, nd.criteriocompetencia_id): nd.nota_decimal
        for nd in NotaDetalle.objects.filter(
            alumno_matricula__in=matriculas,
            criteriocompetencia__in=columnas_cc
        )
    }

    promedios_existentes = {
        (cc.alumno_matricula_id, cc.curriculacompetencia_id): cc
        for cc in CalificacionCompetencia.objects.filter(
            alumno_matricula__in=matriculas,
            curso=curso,
            periodo=periodo_actual
        )
    }

    filas_matriz = []
    for mat in matriculas:
        celdas_notas = []
        for cc in columnas_cc:
            celdas_notas.append({
                'cc_id': cc.id,
                'valor': notas_existentes.get((mat.id, cc.id), ''),
            })

        celdas_promedios = []
        for comp in competencias:
            calif = promedios_existentes.get((mat.id, comp.id))
            celdas_promedios.append({
                'numero': comp.numero,
                'promedio': calif.promedio_numerico if calif else '-',
                'literal': calif.calificacion_literal if calif else '-',
            })

        filas_matriz.append({
            'matricula': mat,
            'notas': celdas_notas,
            'promedios': celdas_promedios,
        })

    return render(request, 'academico/registro_notas.html', {
        'curso': curso,
        'periodos': periodos,
        'periodo_actual': periodo_actual,
        'columnas_cc': columnas_cc,
        'competencias': competencias,
        'filas_matriz': filas_matriz,
    })