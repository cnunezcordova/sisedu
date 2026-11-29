from django.db import models
from alumnos.models import Alumno, Apoderado
from academico.models import AnioAcademico, Matricula

# ------------------------------------------------------------------ #
# 15. Concepto de pago                                                #
# ------------------------------------------------------------------ #
class ConceptoPago(models.Model):
    nombre = models.CharField(max_length=255, null=True, blank=True)
    es_recurrente = models.BooleanField(null=True, blank=True)

    class Meta:
        db_table = 'ConceptoPago'
        verbose_name = 'Concepto de pago'
        verbose_name_plural = 'Conceptos de pago'

    def __str__(self):
        return self.nombre or f"Concepto #{self.pk}"


# ------------------------------------------------------------------ #
# 16. Tarifa anual                                                    #
# ------------------------------------------------------------------ #
class TarifaAnual(models.Model):
    anioacademico = models.ForeignKey(
        AnioAcademico, on_delete=models.PROTECT,
        null=True, blank=True, db_column='anioacademico_id',
        related_name='tarifas',
    )
    conceptopago = models.ForeignKey(
        ConceptoPago, on_delete=models.PROTECT,
        null=True, blank=True, db_column='conceptopago_id',
        related_name='tarifas',
    )
    nivel = models.CharField(max_length=50, null=True, blank=True)
    monto = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = 'TarifaAnual'
        verbose_name = 'Tarifa anual'
        verbose_name_plural = 'Tarifas anuales'

    def __str__(self):
        return f"{self.conceptopago} - {self.nivel} - S/ {self.monto}"


# ------------------------------------------------------------------ #
# 17. Obligación de pago                                              #
# ------------------------------------------------------------------ #
# NOTE: the original table name contains a typo ("ObligagionPago").
#       We keep it in db_table to remain compatible with the existing DB,
#       while using a clean class name.
# ------------------------------------------------------------------ #
class ObligacionPago(models.Model):
    matricula = models.ForeignKey(
        Matricula, on_delete=models.PROTECT,
        null=True, blank=True, db_column='matricula_id',
        related_name='obligaciones_pago',
    )
    tarifaanual = models.ForeignKey(
        TarifaAnual, on_delete=models.PROTECT,
        null=True, blank=True, db_column='tarifaanual_id',
        related_name='obligaciones',
    )
    descripcion = models.CharField(max_length=255, null=True, blank=True)
    monto_pactado = models.FloatField(null=True, blank=True)
    estado = models.CharField(max_length=50, null=True, blank=True)
    fecha_vencimiento = models.DateField(null=True, blank=True)

    class Meta:
        db_table = 'ObligagionPago'
        verbose_name = 'Obligación de pago'
        verbose_name_plural = 'Obligaciones de pago'

    def __str__(self):
        return f"{self.descripcion or ''} - {self.monto_pactado}"


# ------------------------------------------------------------------ #
# 18. Comprobante de pago                                             #
# ------------------------------------------------------------------ #
class ComprobantePago(models.Model):
    obligacionpago = models.ForeignKey(
        ObligacionPago, on_delete=models.PROTECT,
        null=True, blank=True, db_column='obligacionpago_id',
        related_name='comprobantes',
    )
    apoderado = models.ForeignKey(
        Apoderado, on_delete=models.PROTECT,
        null=True, blank=True, db_column='apoderado_id',
        related_name='comprobantes_pago',
    )
    monto_pagado = models.FloatField(null=True, blank=True)
    fecha_pago = models.DateField(null=True, blank=True)
    metodo_pago = models.CharField(max_length=50, null=True, blank=True)
    numero_operacion = models.CharField(max_length=100, null=True, blank=True)
    numero_comprobante = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        db_table = 'ComprobantePago'
        verbose_name = 'Comprobante de pago'
        verbose_name_plural = 'Comprobantes de pago'

    def __str__(self):
        return f"Comprobante {self.numero_comprobante or self.pk}"


# Create your models here.
