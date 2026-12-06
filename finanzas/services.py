import calendar
from datetime import date
from django.db.models import Q
from .models import TarifaAnual, ObligacionPago

MESES_ESCOLARES = [
    (3, 'Marzo'),
    (4, 'Abril'),
    (5, 'Mayo'),
    (6, 'Junio'),
    (7, 'Julio'),
    (8, 'Agosto'),
    (9, 'Septiembre'),
    (10, 'Octubre'),
    (11, 'Noviembre'),
    (12, 'Diciembre'),
]


def generar_cronograma_pagos(matricula):
    """
    Genera automáticamente las cuentas por cobrar (Matrícula + 10 Pensiones)
    para una matrícula recién creada, según las tarifas vigentes del año y nivel.
    """
    nivelgrado = matricula.nivelgrado
    anio_academico = nivelgrado.anioacademico
    anio_numero = anio_academico.anio
    nivel_alumno = nivelgrado.nivel  # 'I', 'P' o 'S'

    # Buscar tarifas del año que apliquen al nivel del alumno o a todos (nivel=None / vacío)
    tarifas = TarifaAnual.objects.filter(
        anioacademico=anio_academico
    ).filter(
        Q(nivel=nivel_alumno) | Q(nivel__isnull=True) | Q(nivel='')
    ).select_related('conceptopago')

    cuentas_a_crear = []

    for tarifa in tarifas:
        if not tarifa.conceptopago.es_recurrente:
            # Pago único (ej. Derecho de Matrícula, Agenda): vence el día de la matrícula
            cuentas_a_crear.append(
                ObligacionPago(
                    matricula=matricula,
                    tarifaanual=tarifa,
                    descripcion=f"{tarifa.conceptopago.nombre} {anio_numero}",
                    monto_pactado=tarifa.monto,
                    fecha_vencimiento=matricula.fecha_matricula,
                    estado='PENDIENTE',
                )
            )
        else:
            # Pago recurrente (Pensión Mensual): genera las 10 cuotas (Marzo - Diciembre)
            for num_mes, nombre_mes in MESES_ESCOLARES:
                # Obtener el último día del mes (ej. 31 para marzo, 30 para abril)
                ultimo_dia = calendar.monthrange(anio_numero, num_mes)[1]
                fecha_venc = date(anio_numero, num_mes, ultimo_dia)

                cuentas_a_crear.append(
                    ObligacionPago(
                        matricula=matricula,
                        tarifaanual=tarifa,
                        descripcion=f"{tarifa.conceptopago.nombre} - {nombre_mes} {anio_numero}",
                        monto_pactado=tarifa.monto,
                        fecha_vencimiento=fecha_venc,
                        estado='PENDIENTE',
                    )
                )

    # Inserción masiva en una sola consulta SQL
    if cuentas_a_crear:
        ObligacionPago.objects.bulk_create(cuentas_a_crear)

    return len(cuentas_a_crear)