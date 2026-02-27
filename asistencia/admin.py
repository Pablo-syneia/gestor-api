from django.contrib import admin
from .models import Ubicacion, RegistroAsistencia, Funcionario, Sede

@admin.register(Ubicacion)
class UbicacionAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'codigo_qr', 'latitud', 'longitud', 'radio_permitido')
    search_fields = ('nombre', 'codigo_qr')

@admin.register(RegistroAsistencia)
class RegistroAsistenciaAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'tipo', 'ubicacion', 'fecha_hora')
    list_filter = ('tipo', 'ubicacion', 'fecha_hora')
    #date_hierarchy = 'fecha_hora'
    
@admin.register(Funcionario)
class FuncionarioAdmin(admin.ModelAdmin):
    list_display = ('cedula', 'nombreApellido', 'user', 'estado', 'sede_id')
    search_fields = ('cedula', 'nombreApellido')
    list_filter = ('estado', 'sede_id')
    
@admin.register(Sede) # Cambia 'Sede' por el nombre real de tu clase
class SedeAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre_sede')
    search_fields = ('nombre_sede',)
