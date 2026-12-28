import os
import openpyxl
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from alumnos.models import Personal
from academico.models import (
    AnioAcademico, NivelGrado, CurriculaCurso, CurriculaCompetencia, Curso
)
from finanzas.models import ConceptoPago
from datetime import datetime, date

def _parsear_fecha(valor):
    """Convierte celdas de fecha de Excel (datetime o texto 'YYYY-MM-DD' / 'DD/MM/YYYY') a date."""
    if not valor:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = str(valor).strip()
    for fmt in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(texto, fmt).date()
        except ValueError:
            continue
    return None


class Command(BaseCommand):
    help = 'Carga datos maestros iniciales (Personal, Currícula, Competencias, Conceptos y Cursos) desde un Excel.'

    def add_arguments(self, parser):
        parser.add_argument(
            'ruta_excel',
            type=str,
            help='Ruta al archivo .xlsx con la estructura inicial (ej. datos_iniciales.xlsx)'
        )

    @transaction.atomic
    def handle(self, *args, **options):
        ruta = options['ruta_excel']
        if not os.path.exists(ruta):
            raise CommandError(f"No se encontró el archivo: {ruta}")

        wb = openpyxl.load_workbook(ruta, data_only=True)
        self.stdout.write(self.style.NOTICE(f"Leyendo archivo: {ruta}..."))

        # 1. PERSONAL (Docentes / Tutores)
        if 'Personal' in wb.sheetnames:
            ws = wb['Personal']
            count = 0
            filas = ws.iter_rows(values_only=True)
            encabezados = [str(col).strip().lower() for col in next(filas)] # Fila 1: ['dni', 'nombres', 'fecha_nacimiento', ...]

            for num_fila, row in enumerate(filas, start=2):
                datos = dict(zip(encabezados, row)) # Ej: {'dni': '12345678', 'nombres': 'Juan', 'fecha_nacimiento': ...}
                if not datos.get('dni'):
                    continue

                Personal.objects.update_or_create(
                    dni=str(datos['dni']).strip(),
                    defaults={
                        'tipodni': str(datos.get('tipodni') or 'DNI').strip(),
                        'nombres': str(datos.get('nombres') or '').strip(),
                        'apellidop': str(datos.get('apellidop') or '').strip(),
                        'apellidom': str(datos.get('apellidom') or '').strip(),
                        'tipo': str(datos.get('tipo') or 'DOCENTE').strip(),
                        'sexo': str(datos.get('sexo') or '').strip(),
                        'fecha_nacimiento': _parsear_fecha(datos.get('fecha_nacimiento')),
                        'telefono': str(datos.get('telefono') or '').strip(),
                    }
                )
                count += 1
            self.stdout.write(self.style.SUCCESS(f"✔ Personal procesado: {count} registros."))

        # 2. CURRÍCULA: CURSOS BASE
        if 'Curricula' in wb.sheetnames:
            ws = wb['Curricula']
            count = 0
            filas = ws.iter_rows(values_only=True)
            encabezados = [str(col).strip().lower() for col in next(filas)]

            for num_fila, row in enumerate(filas, start=2):
                datos = dict(zip(encabezados, row))
                if not datos.get('nombre') or not datos.get('nivel'):
                    continue
                CurriculaCurso.objects.update_or_create(
                    nombre=str(datos['nombre']).strip(),
                    nivel=str(datos['nivel']).strip(),
                    defaults={
                        'nombre_corto': str(datos.get('nombre_corto') or '').strip(),
                    }
                )
                count += 1
            self.stdout.write(self.style.SUCCESS(f"✔ Currícula (Cursos base): {count} registros."))

        # 3. CURRÍCULA: COMPETENCIAS
        if 'Competencias' in wb.sheetnames:
            ws = wb['Competencias']
            count = 0
            filas = ws.iter_rows(values_only=True)
            encabezados = [str(col).strip().lower() for col in next(filas)]

            for num_fila, row in enumerate(filas, start=2):
                datos = dict(zip(encabezados, row))
                if not datos.get('curso_nombre') or not datos.get('nivel') or datos.get('numero'):
                    continue

                curso_nombre = str(datos['curso_nombre']).strip().upper()
                nivel = str(datos['nivel']).strip().upper()
                numero = int(datos['numero'])

                try:
                    # 1. Buscar estrictamente el curso padre (no lo crea si falta)
                    curso_obj = CurriculaCurso.objects.get(
                        nombre=curso_nombre,
                        nivel=nivel,
                    )
                except CurriculaCurso.DoesNotExist:
                    # Opción A (Advertir y saltar la fila sin detener el resto):
                    self.stdout.write(
                        self.style.WARNING(
                            f"Fila {num_fila} omitida: El curso '{curso_nombre}' ({nivel}) no existe en la pestaña Curricula."
                        )
                    )
                    continue
                    # Opción B (Si prefieres abortar toda la transacción ante cualquier error):
                    # raise CommandError(f"Fila {num_fila}: El curso '{curso_nombre}' ({nivel}) no existe en Curricula.")

                # 2. Actualizar o crear la competencia asociada al curso encontrado
                CurriculaCompetencia.objects.update_or_create(
                    curriculacurso=curso_obj,
                    numero=numero,
                    defaults={
                        'nombre_corto': str(datos.get('nombre_corto') or '').strip(),
                        'descripcion_larga': str(datos.get('descripcion_larga') or '').strip(),
                    }
                )
                count += 1
            self.stdout.write(self.style.SUCCESS(f"✔ Competencias procesadas: {count} registros."))

        # 4. CONCEPTOS DE PAGO
        if 'Conceptos' in wb.sheetnames:
            ws = wb['Conceptos']
            count = 0
            filas = ws.iter_rows(values_only=True)
            encabezados = [str(col).strip().lower() for col in next(filas)]

            for num_fila, row in enumerate(filas, start=2):
                if not datos.get('nombre'):
                    continue

                nombre = str(datos['nombre']).strip().upper()
                es_rec = str(datos['es_recurrente'] or '').strip().upper() in ('SI', 'SÍ', 'TRUE', '1')
                ConceptoPago.objects.update_or_create(
                    nombre=nombre,
                    defaults={'es_recurrente': es_rec}
                )
                count += 1
            self.stdout.write(self.style.SUCCESS(f"✔ Conceptos de pago procesados: {count} registros."))
        
        self.stdout.write(self.style.SUCCESS("¡Carga inicial completada con éxito!"))