from django import forms
from .models import Alumno, Apoderado
from academico.models import Matricula, NivelGrado



class AlumnoForm(forms.ModelForm):
    class Meta:
        model = Alumno
        fields = [
            'dni',
            'tipodni',
            'validado_reniec',
            'codigo_estudiante',
            'nombres',
            'apellidop',
            'apellidom',
            'sexo',
            'fecha_nacimiento',
            'telefono',
            'activo'
        ]
        widgets = {
            'fecha_nacimiento': forms.DateInput(attrs={'type': 'date'}),
        }

class ApoderadoForm(forms.ModelForm):
    class Meta:
        model = Apoderado
        fields = [
            'dni',
            'tipodni',
            'nombres',
            'apellidop',
            'apellidom',
            'sexo',
            'fecha_nacimiento',
            'telefono',
        ]
        widgets = {
            'fecha_nacimiento': forms.DateInput(attrs={'type': 'date'}),
        }

class MatriculaForm(forms.ModelForm):
    class Meta:
        model = Matricula
        fields = [
            'alumno',
            'estado',
            'responsable_apoderado',
            'nivelgrado',
            'fecha_matricula'
        ]
        widgets = {
            'fecha_matricula': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['nivelgrado'].queryset = NivelGrado.objects.filter(anioacademico__estado="ACTIVO").select_related('anioacademico')

    def clean(self):
        cleaned_data = super().clean()
        alumno = cleaned_data.get('alumno')
        nivelgrado = cleaned_data.get('nivelgrado')

        if alumno and nivelgrado:
            ya_matriculado = Matricula.objects.filter(alumno=alumno, nivelgrado__anioacademico=nivelgrado.anioacademico).exists()
            if ya_matriculado:
                raise forms.ValidationError(
                    f"El estudiante {alumno} ya cuenta con matrícula registrada en el {nivelgrado.anioacademico}."
                )
        return cleaned_data