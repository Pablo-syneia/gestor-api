import qrcode
import openpyxl
import math
from io import BytesIO
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import logout
from django.utils import timezone
from django.utils.timezone import localtime
from django.urls import reverse
from datetime import timedelta
import locale
from .models import Ubicacion, RegistroAsistencia, Funcionario # Asegúrate de importar Funcionario

@staff_member_required(login_url='login')
def dashboard_view(request):
    registros = RegistroAsistencia.objects.all().select_related('usuario', 'ubicacion').order_by('-fecha_hora')[:50]
    context = {'marcas': registros}
    
    # Manejo de AJAX para el auto-refresh
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return render(request, 'tabla_parcial.html', context)
    
    return render(request, 'dashboard.html', context)

def beneficios_view(request):
    return render(request, 'beneficios.html')

def calcular_distancia(lat1, lon1, lat2, lon2):
    R = 6371000 # Metros
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def generar_qr(request, ubicacion_id):
    ubicacion = get_object_or_404(Ubicacion, id=ubicacion_id)
    base_url = "https://b54f-2800-a4-2b69-f600-2d2d-c225-6270-7331.ngrok.app" 
    url_marcar = f"{base_url}/marcar/{ubicacion.codigo_qr}/"
    img = qrcode.make(url_marcar)
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return HttpResponse(buffer.getvalue(), content_type="image/png")

@login_required
def marcar_asistencia(request, codigo_qr):
    try:
        datos_funcionario = request.user.perfil 
    except Exception:
        return HttpResponse(
            f"❌ Error: El usuario <b>{request.user.username}</b> no tiene un perfil de funcionario vinculado.", 
            status=403
        )

    ubicacion = get_object_or_404(Ubicacion, codigo_qr=codigo_qr)
    
    # --- LÓGICA PARA DETERMINAR SI ES ENTRADA O SALIDA ---
    # Lo calculamos aquí para usarlo tanto en el GET como en el POST
    ultimo_registro = RegistroAsistencia.objects.filter(usuario=request.user).order_by('-fecha_hora').first()
    tipo_marca = 'SALIDA' if ultimo_registro and ultimo_registro.tipo == 'ENTRADA' else 'ENTRADA'

    if request.method == "POST":
        lat_str = request.POST.get('latitud')
        lon_str = request.POST.get('longitud')
        foto = request.FILES.get('foto_evidencia')

        if not lat_str or not lon_str:
            return HttpResponse("⚠️ Error: Espera a que el GPS obtenga tu ubicación.", status=400)

        try:
            lat_usuario = float(lat_str.replace(',', '.'))
            lon_usuario = float(lon_str.replace(',', '.'))
        except ValueError:
            return HttpResponse("⚠️ Coordenadas no válidas.", status=400)

        if ubicacion.latitud and ubicacion.longitud:
            distancia = calcular_distancia(lat_usuario, lon_usuario, float(ubicacion.latitud), float(ubicacion.longitud))
            if distancia > ubicacion.radio_permitido:
                return HttpResponse(f"🚫 Fuera de rango: Estás a {int(distancia)}m. El límite es {ubicacion.radio_permitido}m.")

        # Guardamos el registro con el tipo que calculamos al inicio
        nuevo_registro = RegistroAsistencia.objects.create(
            usuario=request.user,
            ubicacion=ubicacion,
            tipo=tipo_marca,
            latitud_marcada=lat_usuario,
            longitud_marcada=lon_usuario,
            foto_evidencia=foto
        )

        return render(request, 'resultado_asistencia.html', {'registro': nuevo_registro})

    # En el GET, pasamos 'tipo_marca' al HTML
    return render(request, 'validar_ubicacion.html', {
        'ubicacion': ubicacion,
        'tipo': tipo_marca  # <--- Esto es lo que usará el JS en el template
    })

def cerrar_sesion(request):
    logout(request)
    return redirect('/accounts/login/')

@staff_member_required(login_url='login')
def exportar_asistencia_excel(request):
    # Configuramos el idioma a español para las fechas
    try:
        # En Windows suele ser 'es_ES' o 'Spanish_Spain'
        # En Linux/PythonAnywhere suele ser 'es_ES.UTF-8'
        locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')
    except locale.Error:
        try:
            locale.setlocale(locale.LC_TIME, 'es_ES')
        except locale.Error:
            pass # Si falla, usará el formato por defecto

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Reporte SIGAG"
    headers = ['Fecha', 'Funcionario', 'CI', 'Sede', 'Hora Entrada', 'Hora Salida', 'Total Horas']
    ws.append(headers)

    registros = RegistroAsistencia.objects.all().select_related('usuario', 'ubicacion').order_by('fecha_hora')
    jornadas = {}

    for r in registros:
        fecha_local = localtime(r.fecha_hora)
        fecha_date = fecha_local.date()
        key = (fecha_date, r.usuario.id)

        if key not in jornadas:
            jornadas[key] = {
                'fecha_obj': fecha_local, # Guardamos el objeto para formatear después
                'nombre': f"{r.usuario.first_name} {r.usuario.last_name}",
                'ci': r.usuario.username,
                'sede': r.ubicacion.nombre,
                'entrada': None,
                'salida': None
            }

        if r.tipo == 'ENTRADA' and not jornadas[key]['entrada']:
            jornadas[key]['entrada'] = fecha_local
        elif r.tipo == 'SALIDA':
            jornadas[key]['salida'] = fecha_local

    for j in jornadas.values():
        ent, sal = j['entrada'], j['salida']
        total = "---"
        if ent and sal:
            diff = sal - ent
            h, m = int(diff.total_seconds() // 3600), int((diff.total_seconds() % 3600) // 60)
            total = f"{h}h {m}m"

        # Formateamos la fecha: miércoles, 25 de febrero de 2026
        # %A: día completo, %d: día mes, %B: mes completo, %Y: año
        fecha_formateada = j['fecha_obj'].strftime('%A, %d de %B de %Y')

        ws.append([
            fecha_formateada, j['nombre'], j['ci'], j['sede'],
            ent.strftime('%H:%M:%S') if ent else "Sin registro",
            sal.strftime('%H:%M:%S') if sal else "Sin registro",
            total
        ])

    # Ajuste de ancho de columnas
    for col in ws.columns:
        max_len = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_len:
                    max_len = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[column].width = max_len + 2

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="Reporte_Asistencia_SIGAG.xlsx"'
    wb.save(response)
    return response


dashboard = dashboard_view