from django.db import models
from alumnos.models import Alumno, Apoderado
from academico.models import AnioAcademico, Matricula

# ------------------------------------------------------------------ #
# 15. Concepto de pago                                               #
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

    def save(self, *args, **kwargs):
        if self.nombre:
            self.nombre = self.nombre.strip().upper()
        super().save(*args, **kwargs)

# ------------------------------------------------------------------ #
# 16. Tarifa anual                                                   #
# ------------------------------------------------------------------ #
class TarifaAnual(models.Model):
    class Nivel(models.TextChoices):
        INICIAL = 'I', 'Inicial'
        PRIMARIA = 'P', 'Primaria'
        SECUNDARIA = 'S', 'Secundaria'
    anioacademico = models.ForeignKey(
        AnioAcademico, on_delete=models.PROTECT,
        null=True, blank=True, db_column='anioacademico_id'
    )
    conceptopago = models.ForeignKey(
        ConceptoPago, on_delete=models.PROTECT,
        null=True, blank=True, db_column='conceptopago_id'
    )
    nivel = models.CharField(max_length=50, null=True, blank=True, choices=Nivel.choices)
    monto = models.DecimalField(null=True, blank=True, max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'TarifaAnual'
        verbose_name = 'Tarifa anual'
        verbose_name_plural = 'Tarifas anuales'

    def __str__(self):
        return f"{self.conceptopago} - {self.nivel} - S/ {self.monto}"


# ------------------------------------------------------------------ #
# 17. Obligación de pago                                             #
# ------------------------------------------------------------------ #
class ObligacionPago(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = 'PENDIENTE'
        PAGADO = 'PAGADO'
    matricula = models.ForeignKey(
        Matricula, on_delete=models.PROTECT,
        null=True, blank=True, db_column='matricula_id',
    )
    tarifaanual = models.ForeignKey(
        TarifaAnual, on_delete=models.PROTECT,
        null=True, blank=True, db_column='tarifaanual_id'
    )
    descripcion = models.CharField(max_length=255, null=True, blank=True)
    monto_pactado = models.DecimalField(null=True, blank=True, max_digits=10, decimal_places=2, verbose_name='monto pactado')
    estado = models.CharField(max_length=50, null=True, blank=True, choices=Estado.choices)
    fecha_vencimiento = models.DateField(null=True, blank=True, verbose_name='fecha de vencimiento')

    class Meta:
        db_table = 'ObligacionPago'
        verbose_name = 'Obligación de pago'
        verbose_name_plural = 'Obligaciones de pago'

    def __str__(self):
        return f"{self.descripcion or ''} - {self.monto_pactado}"

    def save(self, *args, **kwargs):
        if self.descripcion:
            self.descripcion = self.descripcion.strip().upper()
        super().save(*args, **kwargs)


# ------------------------------------------------------------------ #
# 18. Comprobante de pago                                            #
# ------------------------------------------------------------------ #
class ComprobantePago(models.Model):
    class MetodoPago(models.TextChoices):
        EFECTIVO = 'EFECTIVO', 'Efectivo'
        YAPE_PLIN = 'YAPE_PLIN', 'Yape / Plin'
        TRANSFERENCIA = 'TRANSFERENCIA', 'Transferencia Bancaria'
        TARJETA = 'TARJETA', 'Tarjeta de Débito / Crédito'
    apoderado = models.ForeignKey(
        Apoderado, on_delete=models.PROTECT,
        null=True, blank=True, db_column='apoderado_id',
    )
    monto_total = models.DecimalField(null=True, blank=True, max_digits=10, decimal_places=2, verbose_name='monto total')
    fecha_pago = models.DateField(null=True, blank=True, verbose_name='fecha de pago')
    metodo_pago = models.CharField(max_length=50, null=True, blank=True, choices=MetodoPago.choices, verbose_name='método de pago')
    numero_operacion = models.CharField(max_length=50, null=True, blank=True, verbose_name='número de operación (YAPE, PLIN, TRANSFERENCIA)')
    numero_comprobante = models.CharField(max_length=50, null=True, blank=True, unique=True, verbose_name='número de comprobante (UCV)')

    class Meta:
        db_table = 'ComprobantePago'
        verbose_name = 'Comprobante de pago'
        verbose_name_plural = 'Comprobantes de pago'

    def __str__(self):
        return f"Comprobante {self.numero_comprobante or self.pk}"

# ------------------------------------------------------------------ #
# 19. Detalle de pago (Reparto del comprobante entre cuotas)         #
# ------------------------------------------------------------------ #
class DetallePago(models.Model):
    comprobantepago = models.ForeignKey(
        ComprobantePago, on_delete=models.PROTECT,
        null=True, blank=True, db_column='comprobantepago_id',
    )
    obligacionpago = models.ForeignKey(
        ObligacionPago, on_delete=models.PROTECT,
        null=True, blank=True, db_column='obligacionpago_id',
    )
    monto_aplicado = models.DecimalField(null=True, blank=True, max_digits=10, decimal_places=2, verbose_name='monto aplicado')

    class Meta:
        db_table = 'DetallePago'
        verbose_name = 'Detalle de pago'
        verbose_name_plural = 'Detalles de pago'

    def __str__(self):
        return f"{self.comprobantepago} -> {self.obligacionpago} (S/ {self.monto_aplicado})"

# Create your models here.
