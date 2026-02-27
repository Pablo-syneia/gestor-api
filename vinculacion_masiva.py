import os
import django
import sys

# 1. Configuración de rutas para que encuentre 'config.settings'
directorio_actual = os.path.dirname(os.path.abspath(__file__))
sys.path.append(directorio_actual)
# Agregamos la carpeta interna donde está la configuración
sys.path.append(os.path.join(directorio_actual, 'sigag')) 

# 2. Configurar el entorno de Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings') 
django.setup()

from django.contrib.auth.models import User
from asistencia.models import Funcionario

def vincular_usuarios():
    # EL CAMBIO CLAVE: Quitamos 'user__isnull=True' para poder actualizar 
    # a los que ya existen y hoy dicen "Funcionario".
    funcionarios_activos = Funcionario.objects.filter(estado__iexact='alta')
    
    password_inicial = "michigan1710" 
    conteo_nuevos = 0
    conteo_actualizados = 0
    
    total = funcionarios_activos.count()
    print(f"Iniciando proceso para {total} funcionarios activos...")
    
    for f in funcionarios_activos:
        try:
            # Validación para evitar error si la cédula es NULL en la DB
            if not f.cedula:
                print(f"⚠️ Saltando ID {f.id}: Cédula vacía.")
                continue

            # Limpiamos la CI (solo números) para el username
            username = "".join(filter(str.isdigit, f.cedula))
            
            if not username:
                continue
            
            # Limpiamos y formateamos el nombre real
            if f.nombreApellido and f.nombreApellido.strip():
                # .title() convierte "JUAN PEREZ" en "Juan Perez"
                partes = f.nombreApellido.strip().title().split(' ', 1)
                nombre = partes[0]
                apellido = partes[1] if len(partes) > 1 else ""
            else:
                nombre = "Funcionario"
                apellido = username

            # update_or_create: Si no existe lo crea, si existe actualiza nombre/apellido
            user, created = User.objects.update_or_create(
                username=username,
                defaults={
                    'first_name': nombre,
                    'last_name': apellido,
                }
            )
            
            # Si el usuario es nuevo, le ponemos la contraseña
            if created:
                user.set_password(password_inicial)
                user.save()
                conteo_nuevos += 1
            else:
                conteo_actualizados += 1
            
            # Aseguramos el vínculo en la tabla funcionarios (columna user_id)
            f.user = user
            f.save()
            
            print(f"✅ [{'Nuevo' if created else 'Actualizado'}] {nombre} {apellido} ({username})")

        except Exception as e:
            print(f"❌ Error en funcionario ID {f.id} (CI: {f.cedula}): {e}")

    print(f"\n--- ✅ PROCESO FINALIZADO ---")
    print(f"Total procesados: {total}")
    print(f"Usuarios creados: {conteo_nuevos}")
    print(f"Usuarios actualizados: {conteo_actualizados}")

if __name__ == "__main__":
    vincular_usuarios()