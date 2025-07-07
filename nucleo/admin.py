from django.contrib import admin
from .models import Inmobiliaria, Usuario, Propiedad, Alquiler

admin.site.register(Inmobiliaria)
admin.site.register(Usuario)
admin.site.register(Propiedad)
admin.site.register(Alquiler)
