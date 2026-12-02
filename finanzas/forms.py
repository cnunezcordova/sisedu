from django import forms
from .models import Pago


class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['apoderado', 'monto_pagado', 'metodo_pago', 'numero_operacion']