from django import forms
from .models import ComprobantePago


class ComprobantePagoForm(forms.ModelForm):
    class Meta:
        model = ComprobantePago
        fields = [
            'apoderado', 
            'monto_total', 
            'fecha_pago', 
            'metodo_pago', 
            'numero_operacion', 
            'numero_comprobante'
        ]
        labels = {
            'monto_total': 'Monto Total Recibido (S/)',
            'numero_operacion': 'N° Operación (Yape / Transferencia)',
            'numero_comprobante': 'N° Recibo / Comprobante',
        }
        widgets = {
            'fecha_pago': forms.DateInput(attrs={'type': 'date'}),
        }