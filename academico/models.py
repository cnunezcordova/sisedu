from django.db import models
from alumnos.models import Personal, Alumno, Apoderado
from django.core.validators import MinValueValidator, MaxValueValidator

# ------------------------------------------------------------------ #
#  1. Año Académico                                                   #
# ------------------------------------------------------------------ #
class AnioAcademico(models.Model):
    class Estado(models.TextChoices):
        REGISTRADO = 'REGISTRADO'
        ACTIVO = 'ACTIVO'
        CERRADO = 'CERRADO'
    anio = models.IntegerField(unique=True, verbose_name='año')
    nombre = models.CharField(max_length=255, null=True, blank=True)
    fecha_inicio = models.DateField(null=True, blank=True, verbose_name='fecha de inicio')
    fecha_fin = models.DateField(null=True, blank=True, verbose_name='fecha final')
    estado = models.CharField(
        max_length=50, 
        null=True, 
        blank=True,
        choices=Estado.choices,
        default=Estado.REGISTRADO
    )

    class Meta:
        db_table = 'AnioAcademico'
        verbose_name = 'Año Académico'
        verbose_name_plural = 'Años Académicos'

    def __str__(self):
        return f"{self.anio}"

    def save(self, *args, **kwargs):
        if self.nombre:
            self.nombre = self.nombre.strip().upper()
        super().save(*args, **kwargs)

# ------------------------------------------------------------------ #
#  1.5. Periodo (Bimestres / Trimestres del Año Académico)           #
# ------------------------------------------------------------------ #
class Periodo(models.Model):
    class Estado(models.TextChoices):
        ABIERTO = 'ABIERTO', 'Abierto (Permite registro)'
        CERRADO = 'CERRADO', 'Cerrado (Bloqueado)'

    class TipoPeriodo(models.TextChoices):
        BIMESTRE = 'B', 'Bimestre'
        TRIMESTRE = 'T', 'Trimestre'
        SEMESTRE = 'S', 'Semestre'
        ANUAL = 'A', 'Anual'
        VACACIONAL = 'V', 'Vacacional'
    
    anioacademico = models.ForeignKey(
        AnioAcademico, on_delete=models.PROTECT,
        db_column='anioacademico_id',
    )
    numero = models.PositiveSmallIntegerField()  # 1, 2, 3, 4
    tipo = models.CharField(max_length=1, choices=TipoPeriodo.choices, default=TipoPeriodo.BIMESTRE)
    fecha_inicio = models.DateField(null=True, blank=True)
    fecha_fin = models.DateField(null=True, blank=True)
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.ABIERTO,
    )

    class Meta:
        db_table = 'Periodo'
        verbose_name = 'Periodo'
        verbose_name_plural = 'Periodos'
        ordering = ['anioacademico', 'numero']

    def __str__(self):
        return f"{self.tipo}{self.numero} ({self.anioacademico.anio})"


# ------------------------------------------------------------------ #
#  6. NivelGrado (grado + sección + año académico + tutor)             #
# ------------------------------------------------------------------ #
class NivelGrado(models.Model):
    class Nivel(models.TextChoices):
        INICIAL = 'I', 'Inicial'
        PRIMARIA = 'P', 'Primaria'
        SECUNDARIA = 'S', 'Secundaria'
    nivel = models.CharField(
        max_length=1,
        choices=Nivel.choices,
    )
    grado = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(6)])
    
    tutor_personal = models.ForeignKey(
        Personal, on_delete=models.PROTECT,
        null=True, blank=True, db_column='tutor_personal_id',
    )
    anioacademico = models.ForeignKey(
        AnioAcademico, on_delete=models.PROTECT,
        null=True, blank=True, db_column='anioacademico_id',
    )

    class Meta:
        db_table = 'NivelGrado'
        verbose_name = 'Nivel - Grado'
        verbose_name_plural = 'Niveles - Grados'

    def __str__(self):
        return f"{self.nivel}{self.grado} ({self.anioacademico})"


# ------------------------------------------------------------------ #
#  7. Matrícula                                                       #
# ------------------------------------------------------------------ #
# NOTE: The original DDL contained a circular FK:
#       FOREIGN KEY ("id") REFERENCES "Matricula"("nivelgrado_id") on NivelGrado.
#       This means "every NivelGrado must be referenced by at least one
#       Matricula".  This is an existence constraint, not a column FK, and
#       cannot be expressed as a Django field.  Django already exposes the
#       reverse relation via `nivelgrado.matriculas` (see related_name below).
#       Application-level validation should enforce the existence rule if
#       it really is required.
# ------------------------------------------------------------------ #
class Matricula(models.Model):
    class Estado(models.TextChoices):
        EN_PROCESO = 'EN PROCESO'
        DEFINITIVA = 'DEFINITIVA'
        TRASLADADO = 'TRASLADADO'
        RETIRADO = 'RETIRADO'
    alumno = models.ForeignKey(
        Alumno, on_delete=models.PROTECT,
        null=True, blank=True, db_column='alumno_id',
    )
    estado = models.CharField(max_length=50, null=True, blank=True, choices=Estado.choices)
    responsable_apoderado = models.ForeignKey(
        Apoderado, on_delete=models.PROTECT,
        null=True, blank=True, db_column='responsable_apoderado_id',
    )
    nivelgrado = models.ForeignKey(
        NivelGrado, on_delete=models.PROTECT,
        null=True, blank=True, db_column='nivelgrado_id',
    )
    fecha_matricula = models.DateField(null=True, blank=True)

    class Meta:
        db_table = 'Matricula'
        verbose_name = 'Matrícula'
        verbose_name_plural = 'Matrículas'

    def __str__(self):
        return f"Matrícula #{self.pk} - {self.alumno}"


# ------------------------------------------------------------------ #
#  8. Currícula: Curso                                                #
# ------------------------------------------------------------------ #
class CurriculaCurso(models.Model):
    class Nivel(models.TextChoices):
        INICIAL = 'I', 'Inicial'
        PRIMARIA = 'P', 'Primaria'
        SECUNDARIA = 'S', 'Secundaria'
    nombre = models.CharField(max_length=100, null=True, blank=True)
    nombre_corto = models.CharField(max_length=50, null=True, blank=True)
    nivel = models.CharField(max_length=1, null=True, blank=True, choices=Nivel.choices)

    class Meta:
        db_table = 'CurriculaCurso'
        verbose_name = 'Curso (currícula)'
        verbose_name_plural = 'Cursos (currícula)'
        constraints = [
            models.UniqueConstraint(
                fields=['nombre', 'nivel'],
                name='uq_curricula_curso_nombre_nivel'
            )
        ]

    def __str__(self):
        nivel_texto = self.get_nivel_display() or ''
        return f"{self.nombre or ''} ({nivel_texto})".strip()

    def save(self, *args, **kwargs):
        if self.nombre:
            self.nombre = self.nombre.strip().upper()
        if self.nombre_corto:
            self.nombre_corto = self.nombre_corto.strip().upper()
        super().save(*args, **kwargs)

# ------------------------------------------------------------------ #
#  9. Currícula: Competencia                                          #
# ------------------------------------------------------------------ #
class CurriculaCompetencia(models.Model):
    curriculacurso = models.ForeignKey(
        CurriculaCurso, on_delete=models.PROTECT,
        null=True, blank=True, db_column='curriculacurso_id',
    )
    numero = models.IntegerField(null=True, blank=True)
    nombre_corto = models.CharField(max_length=255, null=True, blank=True)
    descripcion_larga = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'CurriculaCompetencia'
        verbose_name = 'Competencia (currícula)'
        verbose_name_plural = 'Competencias (currícula)'

    def __str__(self):
        return f"{self.numero}. {self.nombre_corto or ''}"


# ------------------------------------------------------------------ #
# 10. Curso (dictado en un nivel/grado por un profesor)               #
# ------------------------------------------------------------------ #
class Curso(models.Model):
    nombre = models.CharField(max_length=255, null=True, blank=True)
    profesor_personal = models.ForeignKey(
        Personal, on_delete=models.PROTECT,
        null=True, blank=True, db_column='profesor_personal_id',
    )
    nivelgrado = models.ForeignKey(
        NivelGrado, on_delete=models.PROTECT,
        null=True, blank=True, db_column='nivelgrado_id',
    )
    curriculacurso = models.ForeignKey(
        CurriculaCurso, on_delete=models.PROTECT,
        null=True, blank=True, db_column='curriculacurso_id',
    )

    class Meta:
        db_table = 'Curso'
        verbose_name = 'Curso'
        verbose_name_plural = 'Cursos'

    def __str__(self):
        return f"{self.nombre or ''} - {self.nivelgrado}"

    def save(self, *args, **kwargs):
        if self.nombre:
            self.nombre = self.nombre.strip().upper()
        super().save(*args, **kwargs)


# ------------------------------------------------------------------ #
# 11. Calificación por competencia                                    #
# ------------------------------------------------------------------ #
class CalificacionCompetencia(models.Model):
    class CALIFICACION_LITERAL(models.TextChoices):
        C = 'C'
        B = 'B'
        A = 'A'
        AD = 'AD'
    alumno_matricula = models.ForeignKey(
        Matricula, on_delete=models.PROTECT,
        null=True, blank=True, db_column='alumno_matricula_id',
    )
    curso = models.ForeignKey(
        Curso, on_delete=models.PROTECT,
        null=True, blank=True, db_column='curso_id',
    )
    periodo = models.ForeignKey(
        Periodo, on_delete=models.PROTECT,
        null=True, blank=True, db_column='periodo_id',
    )
    promedio_numerico = models.FloatField(null=True, blank=True)
    calificacion_literal = models.CharField(max_length=2, null=True, blank=True, choices=CALIFICACION_LITERAL.choices)
    conclusion_descriptiva = models.TextField(null=True, blank=True)
    es_manual = models.BooleanField(null=True, blank=True)
    curriculacompetencia = models.ForeignKey(
        CurriculaCompetencia, on_delete=models.PROTECT,
        null=True, blank=True, db_column='curriculacompetencia_id',
    )

    class Meta:
        db_table = 'CalificacionCompetencia'
        verbose_name = 'Calificación por competencia'
        verbose_name_plural = 'Calificaciones por competencia'

    def __str__(self):
        return f"{self.alumno_matricula.alumno.apellidop} - {self.curso} / C{self.curriculacompetencia.numero} - {self.periodo}"


# ------------------------------------------------------------------ #
# 12. Criterio de evaluación                                          #
# ------------------------------------------------------------------ #
class CriterioEvaluacion(models.Model):
    curso = models.ForeignKey(
        Curso, on_delete=models.PROTECT,
        null=True, blank=True, db_column='curso_id',
    )
    periodo = models.ForeignKey(
        Periodo, on_delete=models.PROTECT,
        null=True, blank=True, db_column='periodo_id',
    )
    nombre = models.CharField(max_length=255, null=True, blank=True)
    nombre_corto = models.CharField(max_length=10, null=True, blank=True)

    class Meta:
        db_table = 'CriterioEvaluacion'
        verbose_name = 'Criterio de evaluación'
        verbose_name_plural = 'Criterios de evaluación'

    def __str__(self):
        return f"{self.nombre or ''} - {self.periodo or ''}"

    def save(self, *args, **kwargs):
        if self.nombre_corto:
            self.nombre_corto = self.nombre_corto.strip().upper()
        super().save(*args, **kwargs)


# ------------------------------------------------------------------ #
# 13. Vínculo Criterio <-> Competencia (con peso)                     #
# ------------------------------------------------------------------ #
class CriterioCompetencia(models.Model):
    criterioevaluacion = models.ForeignKey(
        CriterioEvaluacion, on_delete=models.PROTECT,
        null=True, blank=True, db_column='criterioevaluacion_id',
    )
    curriculacompetencia = models.ForeignKey(
        CurriculaCompetencia, on_delete=models.PROTECT,
        null=True, blank=True, db_column='curriculacompetencia_id',
    )
    peso = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = 'CriterioCompetencia'
        verbose_name = 'Criterio por Competencia'
        verbose_name_plural = 'Criterios por Competencia'

    def __str__(self):
        return f"{self.criterioevaluacion} - {self.curriculacompetencia} (peso {self.peso})"


# ------------------------------------------------------------------ #
# 14. Nota detalle                                                    #
# ------------------------------------------------------------------ #
class NotaDetalle(models.Model):
    class CALIFICACION_LITERAL(models.TextChoices):
        C = 'C'
        B = 'B'
        A = 'A'
        AD = 'AD'
    criteriocompetencia = models.ForeignKey(
        CriterioCompetencia, on_delete=models.PROTECT,
        null=True, blank=True, db_column='criteriocompetencia_id',
    )
    alumno_matricula = models.ForeignKey(
        Matricula, on_delete=models.PROTECT,
        null=True, blank=True, db_column='alumno_matricula_id',
    )
    nota_decimal = models.FloatField(null=True, blank=True)
    nota_literal = models.CharField(max_length=2, null=True, blank=True, choices=CALIFICACION_LITERAL.choices)

    class Meta:
        db_table = 'NotaDetalle'
        verbose_name = 'Nota de detalle'
        verbose_name_plural = 'Notas de detalle'

    def __str__(self):
        return f"{self.alumno_matricula} - {self.nota_decimal}"



# Create your models here.
