from django import forms
from .models import Periodo, CriterioEvaluacion, CurriculaCompetencia


class CriterioEvaluacionForm(forms.ModelForm):
    competencias = forms.ModelMultipleChoiceField(
        queryset=CurriculaCompetencia.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        label="Competencias que evalúa este criterio",
        help_text="Selecciona una o más competencias de este curso."
    )
    peso_inicial = forms.FloatField(
        initial=1.0,
        min_value=0.01,
        label="Peso por defecto",
        help_text="Usa 1.0 si todas las actividades pesan igual, o porcentajes (ej. 0.40)."
    )

    class Meta:
        model = CriterioEvaluacion
        fields = ['periodo', 'nombre']
        labels = {
            'periodo': 'Periodo Académico',
            'nombre': 'Nombre de la Actividad / Criterio (ej. Práctica Calificada 1)',
        }

    def __init__(self, *args, curso=None, **kwargs):
        super().__init__(*args, **kwargs)
        if curso:
            if curso.nivelgrado and curso.nivelgrado.anioacademico:
                self.fields['periodo'].queryset = Periodo.objects.filter(
                    anioacademico=curso.nivelgrado.anioacademico,
                    estado=Periodo.Estado.ABIERTO
                ).order_by('numero')
            if curso.curriculacurso:
                self.fields['competencias'].queryset = CurriculaCompetencia.objects.filter(
                    curriculacurso=curso.curriculacurso
                ).order_by('numero')