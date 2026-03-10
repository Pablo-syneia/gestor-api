from django.urls import path
from . import views


urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    # La ruta será algo como: /qr/001/
    path('qr/<int:ubicacion_id>/', views.generar_qr, name='generar_qr'),
    path('marcar/<str:codigo_qr>/', views.marcar_asistencia, name='marcar_asistencia'),
    path('salir/', views.cerrar_sesion, name='cerrar_sesion'),
    path('beneficios/', views.beneficios_view, name='beneficios'),
    path('dashboard/exportar/', views.exportar_asistencia_excel, name='exportar_excel'),
    path('mapa-asistencias/', views.mapa_asistencia_view, name='mapa_asistencia'),
    path('marcar-selfie/', views.marcar_asistencia_selfie, name='marcar_selfie'),
]