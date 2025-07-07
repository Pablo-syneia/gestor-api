from django.contrib import admin
from django.urls import path
from nucleo.views import pagina_inicio

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', pagina_inicio, name='inicio'), 
]