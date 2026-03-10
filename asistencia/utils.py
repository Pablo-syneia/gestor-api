# tu_app/utils.py
from datetime import datetime
from django.utils import timezone
from .models import RegistroAsistencia

def obtener_estado_asistencia(funcionario):
    ahora = timezone.localtime(timezone.now())
    hoy = ahora.date()
    
    # 1. Determinar el horario de entrada según el día
    entrada_asignada = None
    if funcionario.tipo_horario == 'LV' and 0 <= hoy.weekday() <= 4:
        entrada_asignada = funcionario.hora_entrada_lv
    # Puedes agregar LJ, S, etc. aquí luego

    if not entrada_asignada:
        return "FUERA_HORARIO", None

    # 2. Buscar la marca de ENTRADA de hoy
    marcacion = RegistroAsistencia.objects.filter(
        usuario=funcionario.user,
        tipo='ENTRADA',
        fecha_hora__date=hoy
    ).first()

    # 3. Lógica de estados
    if marcacion:
        hora_marca = timezone.localtime(marcacion.fecha_hora).time()
        # Si marcó después de la hora asignada
        if hora_marca > entrada_asignada:
            return "LLEGADA_TARDE", hora_marca
        return "PRESENTE", hora_marca
    
    # 4. Si NO ha marcado aún, ver si ya está retrasado
    if ahora.time() > entrada_asignada:
        return "AUSENTE_ALERTA", entrada_asignada

    return "PENDIENTE", entrada_asignada