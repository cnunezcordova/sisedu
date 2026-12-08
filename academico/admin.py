from django.contrib import admin
from .models import AnioAcademico, Periodo, NivelGrado, Matricula, CurriculaCurso, CurriculaCompetencia, Curso, CalificacionCompetencia, CriterioEvaluacion, CriterioCompetencia, NotaDetalle
# Register your models here.

admin.site.register(AnioAcademico)
admin.site.register(Periodo)
admin.site.register(NivelGrado)
admin.site.register(Matricula)
admin.site.register(CurriculaCurso)
admin.site.register(CurriculaCompetencia)
admin.site.register(Curso)
admin.site.register(CalificacionCompetencia)
admin.site.register(CriterioEvaluacion)
admin.site.register(CriterioCompetencia)
admin.site.register(NotaDetalle)
