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
from datetime import datetime, time
from django.utils.timezone import localtime
from django.urls import reverse
from datetime import timedelta
import locale
from .utils import obtener_estado_asistencia
from .models import Ubicacion, RegistroAsistencia, Funcionario # Asegúrate de importar Funcionario

@staff_member_required(login_url='login')
def dashboard_view(request):
    registros = RegistroAsistencia.objects.all().select_related('usuario', 'ubicacion').order_by('-fecha_hora')[:50]
    
    alertas = []
    # Prueba con tu usuario (reemplaza 'tu_cedula' por el valor real)
    try:
        mi_perfil = Funcionario.objects.get(user__username='pablo') 
        estado, hora_ref = obtener_estado_asistencia(mi_perfil)
        
        # SOLO si no ha marcado y ya es tarde, aparece el banner
        if estado == "AUSENTE_ALERTA":
            alertas.append({
                'funcionario': mi_perfil.nombreApellido,
                'mensaje': f"Falta marcar entrada (Debía: {hora_ref})",
                'clase_css': 'danger'
            })
            
        # Para resaltar en la tabla, pasamos información extra
        # Podríamos marcar quiénes llegaron tarde hoy
        tardanzas_hoy = RegistroAsistencia.objects.filter(
            fecha_hora__date=timezone.now().date(),
            tipo='ENTRADA'
        ).values_list('usuario_id', flat=True) # Esto es simplificado
        
    except Funcionario.DoesNotExist:
        tardanzas_hoy = []

    context = {
        'marcas': registros,
        'alertas': alertas,
        'hoy': timezone.now().date()
    }
    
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
    # 1. Configuración de idioma para fechas
    try:
        locale.setlocale(locale.LC_TIME, 'es_ES.UTF-8')
    except locale.Error:
        try:
            locale.setlocale(locale.LC_TIME, 'es_ES')
        except locale.Error:
            pass 

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Reporte SIGAG"
    
    # AGREGAMOS 'Ver Foto' a los encabezados
    headers = ['Fecha', 'Funcionario', 'CI', 'Sede', 'Hora Entrada', 'Hora Salida', 'Total Horas', 'Ver Foto']
    ws.append(headers)

    registros = RegistroAsistencia.objects.all().select_related('usuario', 'ubicacion').order_by('fecha_hora')
    jornadas = {}

    # Tu dominio estático de ngrok para construir el enlace completo
    base_url = "https://b54f-2800-a4-2b69-f600-2d2d-c225-6270-7331.ngrok.app"

    for r in registros:
        fecha_local = localtime(r.fecha_hora)
        fecha_date = fecha_local.date()
        key = (fecha_date, r.usuario.id)

        if key not in jornadas:
            jornadas[key] = {
                'fecha_obj': fecha_local,
                'nombre': f"{r.usuario.first_name} {r.usuario.last_name}",
                'ci': r.usuario.username,
                'sede': r.ubicacion.nombre,
                'entrada': None,
                'salida': None,
                'foto_url': None # Guardaremos la URL de la foto aquí
            }

        if r.tipo == 'ENTRADA' and not jornadas[key]['entrada']:
            jornadas[key]['entrada'] = fecha_local
            # Si la entrada tiene foto, guardamos el link
            if r.foto_evidencia:
                jornadas[key]['foto_url'] = f"{base_url}{r.foto_evidencia.url}"
                
        elif r.tipo == 'SALIDA':
            jornadas[key]['salida'] = fecha_local
            # Si no hay foto de entrada pero hay de salida, o si preferís la de salida
            if r.foto_evidencia and not jornadas[key]['foto_url']:
                jornadas[key]['foto_url'] = f"{base_url}{r.foto_evidencia.url}"

    for j in jornadas.values():
        ent, sal = j['entrada'], j['salida']
        total = "---"
        if ent and sal:
            diff = sal - ent
            h, m = int(diff.total_seconds() // 3600), int((diff.total_seconds() % 3600) // 60)
            total = f"{h}h {m}m"

        fecha_formateada = j['fecha_obj'].strftime('%A, %d de %B de %Y')

        # Creamos la fila
        row = [
            fecha_formateada, j['nombre'], j['ci'], j['sede'],
            ent.strftime('%H:%M:%S') if ent else "Sin registro",
            sal.strftime('%H:%M:%S') if sal else "Sin registro",
            total
        ]
        
        # Añadimos el link a la celda si existe la foto
        ws.append(row)
        if j['foto_url']:
            # La última celda de esta fila es la columna 'Ver Foto' (columna 8 o 'H')
            last_row = ws.max_row
            ws.cell(row=last_row, column=8).value = "Ver Selfie"
            ws.cell(row=last_row, column=8).hyperlink = j['foto_url']
            ws.cell(row=last_row, column=8).style = "Hyperlink"
        else:
            ws.cell(row=ws.max_row, column=8).value = "Sin Foto"

    # Ajuste de ancho de columnas (añadimos la columna H al bucle)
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


@staff_member_required(login_url='login')
def mapa_asistencia_view(request):
    # 1. Obtener el inicio y fin del día en hora local
    ahora_local = timezone.localtime(timezone.now())
    hoy = ahora_local.date()
    
    # Creamos el inicio del día (00:00:00) y el final (23:59:59)
    inicio_dia = timezone.make_aware(datetime.combine(hoy, time.min))
    fin_dia = timezone.make_aware(datetime.combine(hoy, time.max))

    # 2. Filtrar usando un rango (range)
    registros = RegistroAsistencia.objects.filter(
        fecha_hora__range=(inicio_dia, fin_dia),
        latitud_marcada__isnull=False,
        longitud_marcada__isnull=False
    ).select_related('usuario', 'ubicacion').order_by('-fecha_hora')

    # Debug opcional: imprime en la consola del servidor cuántos registros encontró
    # print(f"DEBUG: Buscando entre {inicio_dia} y {fin_dia}. Encontrados: {registros.count()}")

    return render(request, 'mapa_completo.html', {
        'registros': registros,
        'hoy': hoy
    })
    
@login_required
def marcar_asistencia_selfie(request):
    try:
        # 1. Validar Perfil y Estado
        perfil = request.user.perfil
        if perfil.estado != "ALTA":
            return HttpResponse(f"🚫 Acceso denegado. Su estado actual es: {perfil.estado}", status=403)
    except Exception:
        return HttpResponse("❌ Error: Usuario sin perfil de funcionario.", status=403)

    # 2. Determinar Tipo de Marca
    ultimo_registro = RegistroAsistencia.objects.filter(usuario=request.user).order_by('-fecha_hora').first()
    tipo_marca = 'SALIDA' if ultimo_registro and ultimo_registro.tipo == 'ENTRADA' else 'ENTRADA'

    if request.method == "POST":
        lat_str = request.POST.get('latitud')
        lon_str = request.POST.get('longitud')
        foto = request.FILES.get('foto_evidencia')

        if not foto:
            return HttpResponse("⚠️ Error: La selfie es obligatoria.", status=400)

        # Buscamos la ubicación 'SELFIE' que creamos en el Paso 1
        ubicacion_selfie = get_object_or_404(Ubicacion, codigo_qr='SELFIE')

        # Guardar Registro
        nuevo_registro = RegistroAsistencia.objects.create(
            usuario=request.user,
            ubicacion=ubicacion_selfie,
            tipo=tipo_marca,
            latitud_marcada=float(lat_str.replace(',', '.')),
            longitud_marcada=float(lon_str.replace(',', '.')),
            foto_evidencia=foto
        )

        return render(request, 'resultado_asistencia.html', {'registro': nuevo_registro})

    # GET: Mostrar el formulario de cámara
    return render(request, 'marcar_selfie_libre.html', {'tipo': tipo_marca})

