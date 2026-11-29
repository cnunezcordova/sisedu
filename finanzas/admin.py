from django.contrib import admin
from .models import ConceptoPago, TarifaAnual, ObligacionPago, ComprobantePago

admin.site.register(ConceptoPago)
admin.site.register(TarifaAnual)
admin.site.register(ObligacionPago)
admin.site.register(ComprobantePago)

# Register your models here.
