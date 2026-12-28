from django.db import models

# ------------------------------------------------------------------ #
#  2. Alumno                                                          #
# ------------------------------------------------------------------ #
class Alumno(models.Model):
    class SEXO(models.TextChoices):
        MASCULINO = 'M', 'Masculino'
        FEMENINO = 'F', 'Femenino'
        OTRO = 'O', 'Otro'
    class TipoDNI(models.TextChoices):
        DNI = 'DNI', 'DNI'
        PASAPORTE = 'PASS', 'Pasaporte'
        CE = 'CE', 'Carnet de Extranjería'
    dni = models.CharField(max_length=20, null=True, blank=True)
    tipodni = models.CharField(max_length=20, null=True, blank=True, choices=TipoDNI.choices)
    validado_reniec = models.BooleanField(null=True, blank=True)
    codigo_estudiante = models.CharField(max_length=50, null=True, blank=True)
    nombres = models.CharField(max_length=255, null=True, blank=True)
    apellidop = models.CharField(max_length=255, null=True, blank=True, verbose_name="apellido paterno")
    apellidom = models.CharField(max_length=255, null=True, blank=True, verbose_name="apellido materno")
    sexo = models.CharField(max_length=2, null=True, blank=True, choices=SEXO.choices)
    fecha_nacimiento = models.DateField(null=True, blank=True, verbose_name="fecha de nacimiento")
    telefono = models.CharField(max_length=20, null=True, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'Alumno'
        verbose_name = 'Alumno'
        verbose_name_plural = 'Alumnos'

    def __str__(self):
        return f"{self.nombres or ''} {self.apellidop or ''} {self.apellidom or ''}".strip()

    def save(self, *args, **kwargs):
        if self.nombres:
            self.nombres = self.nombres.strip().upper()
        if self.apellidop:
            self.apellidop = self.apellidop.strip().upper()
        if self.apellidom:
            self.apellidom = self.apellidom.strip().upper()
        super().save(*args, **kwargs)


# ------------------------------------------------------------------ #
#  3. Apoderado                                                       #
# ------------------------------------------------------------------ #
class Apoderado(models.Model):
    class SEXO(models.TextChoices):
        MASCULINO = 'M', 'Masculino'
        FEMENINO = 'F', 'Femenino'
        OTRO = 'O', 'Otro'
    class TipoDNI(models.TextChoices):
        DNI = 'DNI', 'DNI'
        PASAPORTE = 'PASS', 'Pasaporte'
        CE = 'CE', 'Carnet de Extranjería'
    dni = models.CharField(max_length=20, null=True, blank=True)
    tipodni = models.CharField(max_length=20, null=True, blank=True, choices=TipoDNI.choices)
    nombres = models.CharField(max_length=255, null=True, blank=True)
    apellidop = models.CharField(max_length=255, null=True, blank=True, verbose_name="apellido paterno")
    apellidom = models.CharField(max_length=255, null=True, blank=True, verbose_name="apellido materno")
    sexo = models.CharField(max_length=2, null=True, blank=True, choices=SEXO.choices)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    telefono = models.CharField(max_length=20, null=True, blank=True)

    class Meta:
        db_table = 'Apoderado'
        verbose_name = 'Apoderado'
        verbose_name_plural = 'Apoderados'

    def __str__(self):
        return f"{self.nombres or ''} {self.apellidop or ''} {self.apellidom or ''}".strip()

    def save(self, *args, **kwargs):
        if self.nombres:
            self.nombres = self.nombres.strip().upper()
        if self.apellidop:
            self.apellidop = self.apellidop.strip().upper()
        if self.apellidom:
            self.apellidom = self.apellidom.strip().upper()
        super().save(*args, **kwargs)

# ------------------------------------------------------------------ #
#  4. Parentesco (Alumno <-> Apoderado)                               #
# ------------------------------------------------------------------ #
class Parentesco(models.Model):
    class Relacion(models.TextChoices):
        MADRE = 'MADRE'
        PADRE = 'PADRE'
        HERMANO = 'HERMANO'
        ABUELO = 'ABUELO'
        OTRO = 'OTRO'
    alumno = models.ForeignKey(
        Alumno, on_delete=models.PROTECT,
        null=True, blank=True, db_column='alumno_id',
        related_name='parentescos',
    )
    apoderado = models.ForeignKey(
        Apoderado, on_delete=models.PROTECT,
        null=True, blank=True, db_column='apoderado_id',
        related_name='parentescos',
    )
    relacion = models.CharField(max_length=100, null=True, blank=True, choices=Relacion.choices)
    es_principal = models.BooleanField(default=False)

    class Meta:
        db_table = 'Parentesco'
        verbose_name = 'Parentesco'
        verbose_name_plural = 'Parentescos'

    def __str__(self):
        return f"{self.alumno} ↔ {self.apoderado} ({self.relacion or ''})"


# ------------------------------------------------------------------ #
#  5. Personal (docentes, tutores, etc.)                              #
# ------------------------------------------------------------------ #
class Personal(models.Model):
    class SEXO(models.TextChoices):
        MASCULINO = 'M', 'Masculino'
        FEMENINO = 'F', 'Femenino'
        OTRO = 'O', 'Otro'
    class Tipo(models.TextChoices):
        PROF = 'PROF', 'Profesor'
        DIR = 'DIR', 'Director'
        AUX = 'AUX', 'Auxiliar'
        SEC = 'SEC', 'Secretaria'
    class TipoDNI(models.TextChoices):
        DNI = 'DNI', 'DNI'
        PASAPORTE = 'PASS', 'Pasaporte'
        CE = 'CE', 'Carnet de Extranjería'
    tipo = models.CharField(max_length=50, null=True, blank=True, choices=Tipo.choices)
    dni = models.CharField(max_length=20, null=True, blank=True)
    tipodni = models.CharField(max_length=20, null=True, blank=True, choices=TipoDNI.choices)
    nombres = models.CharField(max_length=255, null=True, blank=True)
    apellidop = models.CharField(max_length=255, null=True, blank=True, verbose_name="apellido paterno")
    apellidom = models.CharField(max_length=255, null=True, blank=True, verbose_name="apellido materno")
    sexo = models.CharField(max_length=2, null=True, blank=True, choices=SEXO.choices)
    fecha_nacimiento = models.DateField(null=True, blank=True)
    telefono = models.CharField(max_length=20, null=True, blank=True)

    class Meta:
        db_table = 'Personal'
        verbose_name = 'Personal'
        verbose_name_plural = 'Personal'

    def __str__(self):
        return f"{self.nombres or ''} {self.apellidop or ''} {self.apellidom or ''}".strip()

    def save(self, *args, **kwargs):
        if self.nombres:
            self.nombres = self.nombres.strip().upper()
        if self.apellidop:
            self.apellidop = self.apellidop.strip().upper()
        if self.apellidom:
            self.apellidom = self.apellidom.strip().upper()
        super().save(*args, **kwargs)

# Create your models here.
