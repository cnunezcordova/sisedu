from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction

from .models import (
    AnioAcademico, Periodo, Curso, Matricula, CurriculaCompetencia, 
    CriterioEvaluacion, CriterioCompetencia, NotaDetalle, CalificacionCompetencia
)
from .forms import CriterioEvaluacionForm

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

# Funciones de calculos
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

def _recalcular_promedios_curso(curso, periodo, matriculas, competencias, columnas_cc):
    """Función auxiliar reutilizable para consolidar NotaDetalle -> CalificacionCompetencia."""
    for mat in matriculas:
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
                    periodo=periodo,
                    defaults={
                        'promedio_numerico': promedio,
                        'calificacion_literal': _convertir_a_literal(promedio),
                        'es_manual': False,
                    }
                )

# Funciones de obtencion de listas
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

# FUNCIONES PARA GESTIONAR NOTAS MANUALMENTE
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

# FUNCIONES PARA SUBIR NOTAS DESDE EXCEL
@login_required
def descargar_plantilla_notas(request, curso_id):
    curso = get_object_or_404(
        Curso.objects.select_related('nivelgrado', 'curriculacurso'),
        id=curso_id
    )
    periodo_id = request.GET.get('periodo')
    periodo = get_object_or_404(Periodo, id=periodo_id)

    matriculas = list(
        Matricula.objects.filter(nivelgrado=curso.nivelgrado)
        .select_related('alumno')
        .order_by('alumno__apellidop', 'alumno__apellidom', 'alumno__nombres')
    )

    columnas_cc = list(
        CriterioCompetencia.objects.filter(
            criterioevaluacion__curso=curso,
            criterioevaluacion__periodo=periodo
        ).select_related('criterioevaluacion', 'curriculacompetencia').order_by(
            'curriculacompetencia__numero', 'criterioevaluacion__id'
        )
    )

    if not columnas_cc:
        messages.warning(request, "Configura al menos un criterio de evaluación antes de descargar la plantilla.")
        return redirect(f"/academico/cursos/{curso.id}/criterios/?periodo={periodo.id}")

    notas_existentes = {
        (nd.alumno_matricula_id, nd.criteriocompetencia_id): nd.nota_decimal
        for nd in NotaDetalle.objects.filter(
            alumno_matricula__in=matriculas,
            criteriocompetencia__in=columnas_cc
        )
    }

    # Crear libro Excel
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Notas_{periodo.numero}"

    # Fila 1: IDs técnicos (se ocultará para evitar edición accidental)
    ws.cell(row=1, column=1, value="MATRICULA_ID")
    ws.cell(row=1, column=2, value="ESTUDIANTE")
    for idx, cc in enumerate(columnas_cc, start=3):
        ws.cell(row=1, column=idx, value=cc.id)
    ws.row_dimensions[1].hidden = True

    # Fila 2: Encabezados visibles con estilo
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    headers = ["ID", "Apellidos y Nombres"] + [
        f"C{cc.curriculacompetencia.numero}: {cc.criterioevaluacion.nombre} (P:{cc.peso})"
        for cc in columnas_cc
    ]

    for col_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=2, column=col_idx, value=text)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 38

    # Filas 3+: Estudiantes y notas actuales
    for row_idx, mat in enumerate(matriculas, start=3):
        ws.cell(row=row_idx, column=1, value=mat.id)
        ws.cell(row=row_idx, column=2, value=str(mat.alumno))
        for col_idx, cc in enumerate(columnas_cc, start=3):
            valor = notas_existentes.get((mat.id, cc.id))
            celda = ws.cell(row=row_idx, column=col_idx, value=valor if valor is not None else "")
            celda.alignment = Alignment(horizontal="center")
            ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 18

    nombre_archivo = f"Notas_{curso.nombre}_{curso.nivelgrado}_P{periodo.numero}.xlsx".replace(" ", "_")
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{nombre_archivo}"'
    wb.save(response)
    return response


@login_required
@transaction.atomic
def subir_notas_excel(request, curso_id):
    curso = get_object_or_404(
        Curso.objects.select_related('nivelgrado', 'curriculacurso'),
        id=curso_id
    )
    periodo_id = request.POST.get('periodo_id') or request.GET.get('periodo')
    periodo = get_object_or_404(Periodo, id=periodo_id)

    if request.method != 'POST' or 'archivo_excel' not in request.FILES:
        messages.error(request, "Selecciona un archivo Excel (.xlsx) válido.")
        return redirect(f"/academico/cursos/{curso.id}/notas/?periodo={periodo.id}")

    if periodo.estado == Periodo.Estado.CERRADO:
        messages.error(request, f"El periodo {periodo.nombre} está cerrado y no permite importar notas.")
        return redirect(f"/academico/cursos/{curso.id}/notas/?periodo={periodo.id}")

    archivo = request.FILES['archivo_excel']
    try:
        wb = openpyxl.load_workbook(archivo, data_only=True)
        ws = wb.active
    except Exception:
        messages.error(request, "No se pudo leer el archivo. Asegúrate de subir un formato .xlsx válido.")
        return redirect(f"/academico/cursos/{curso.id}/notas/?periodo={periodo.id}")

    # Mapear columnas válidas desde la Fila 1 (IDs de CriterioCompetencia)
    columnas_cc_validas = {
        cc.id: cc
        for cc in CriterioCompetencia.objects.filter(
            criterioevaluacion__curso=curso,
            criterioevaluacion__periodo=periodo
        )
    }
    matriculas_validas = {
        mat.id: mat
        for mat in Matricula.objects.filter(nivelgrado=curso.nivelgrado)
    }

    mapa_columnas = {}  # {indice_columna_excel: objeto_CriterioCompetencia}
    for col_idx in range(3, ws.max_column + 1):
        cc_id_raw = ws.cell(row=1, column=col_idx).value
        if isinstance(cc_id_raw, int) and cc_id_raw in columnas_cc_validas:
            mapa_columnas[col_idx] = columnas_cc_validas[cc_id_raw]

    if not mapa_columnas:
        messages.error(request, "La plantilla subida no corresponde a este curso o periodo.")
        return redirect(f"/academico/cursos/{curso.id}/notas/?periodo={periodo.id}")

    notas_procesadas = 0
    errores_celdas = 0

    for row_idx in range(3, ws.max_row + 1):
        mat_id_raw = ws.cell(row=row_idx, column=1).value
        if not isinstance(mat_id_raw, int) or mat_id_raw not in matriculas_validas:
            continue

        mat = matriculas_validas[mat_id_raw]

        for col_idx, cc in mapa_columnas.items():
            valor_celda = ws.cell(row=row_idx, column=col_idx).value
            if valor_celda is None or str(valor_celda).strip() == "":
                continue

            try:
                nota_num = float(valor_celda)
                if 0 <= nota_num <= 20:
                    NotaDetalle.objects.update_or_create(
                        alumno_matricula=mat,
                        criteriocompetencia=cc,
                        defaults={
                            'nota_decimal': nota_num,
                            'nota_literal': _convertir_a_literal(nota_num),
                        }
                    )
                    notas_procesadas += 1
                else:
                    errores_celdas += 1
            except (ValueError, TypeError):
                errores_celdas += 1

    # Recalcular promedios consolidados por competencia
    competencias = list(
        CurriculaCompetencia.objects.filter(curriculacurso=curso.curriculacurso).order_by('numero')
    )
    _recalcular_promedios_curso(
        curso, periodo, list(matriculas_validas.values()), competencias, list(mapa_columnas.values())
    )

    msg = f"Importación completada: {notas_procesadas} nota(s) cargadas y promedios actualizados."
    if errores_celdas:
        msg += f" ({errores_celdas} celda(s) ignoradas por estar fuera del rango 0-20)."
    messages.success(request, msg)
    return redirect(f"/academico/cursos/{curso.id}/notas/?periodo={periodo.id}")