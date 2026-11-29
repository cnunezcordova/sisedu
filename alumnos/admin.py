from django.contrib import admin
from .models import Alumno, Apoderado, Parentesco, Personal

admin.site.register(Alumno)
admin.site.register(Apoderado)
admin.site.register(Parentesco)
admin.site.register(Personal)

# Register your models here.
