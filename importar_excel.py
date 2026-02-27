import pandas as pd
import os
import django
#from django.contrib.auth.models import User
import sys

# Configuración de entorno Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings') 
django.setup()
from django.contrib.auth.models import User

from asistencia.models import Funcionario # <--- Cambia 'tu_app' por el nombre de tu app

def migrar_funcionarios(archivo_excel):
    df = pd.read_excel(archivo_excel)
    
    # Diccionario para mapear nombres de sedes a IDs (ajústalo según tu tabla Sedes)
    # Si en el Excel dice "PAYSANDU", esto le asigna el ID que corresponda en tu BD
    """ mapeo_sedes = {
        'PAYSANDU': 4,
        'MONTEVIDEO': 3,
        'ROCHA': 2,
        'MALDONADO':1,
        # Agrega las que necesites
    } """

    for index, row in df.iterrows():
        cedula_str = str(row['CEDULA']).strip()
        
        try:
            # 1. Crear o recuperar el usuario de Django (el login será la cédula)
            user, created = User.objects.get_or_create(
                username=cedula_str,
                defaults={
                    'first_name': str(row['NOMBREAPELLIDO']).split(' ')[0],
                    'is_active': True
                }
            )
            if created:
                user.set_password("michigan1710") # Contraseña inicial: la cédula
                user.save()

            # 2. Obtener el ID de la sede desde la columna LUGARTRABAJO o similar
            # Usamos un valor por defecto (1) si no se encuentra en el mapeo
            #sede_id_final = mapeo_sedes.get(row['SEDE_ID'], 2)

            # 3. Crear el perfil de Funcionario
            Funcionario.objects.update_or_create(
                user=user,
                defaults={
                    'cedula': cedula_str,
                    'Nfunc': row['Nfunc'],
                    'estado': row['ESTADO'],
                    'dir': row['DIR'],
                    'nombreApellido': row['NOMBREAPELLIDO'],
                    'cargo': row['CARGO'],
                    'sede_id': row['SEDE_ID'],
                    'nomDIR': row['nomDir'],
                    'fechaIngreso': str(row['FECHAINGRESO']),
                    'fechaEgreso': str(row['FECHAEGRESO']) if pd.notna(row['FECHAEGRESO']) else None,
                    'lugartrabajo': row['LUGARTRABAJO'],
                    'finContrato': str(row['FinContrato']),
                    'sSalud': row['sSALUD'],
                    'salNominal': str(row['SALNOMINAL']),
                    'programa': row['PROGRAMA'],
                    'obs': row['OBS'] if pd.notna(row['OBS']) else '',
                    'residencia': row['Residencia'],
                    'tipoPago': row['tipoPago'],
                    'codBaja': str(row['CODBAJA']) if pd.notna(row['CODBAJA']) else '',
                    'nacimiento': str(row['NACIMIENTO']),
                    'adendas': row['ADENDA'] if pd.notna(row['ADENDA']) else '',
                }
            )
            print(f"Procesado: {row['NOMBREAPELLIDO']} ({cedula_str})")

        except Exception as e:
            print(f"Error en fila {index} (Cédula {cedula_str}): {e}")

if __name__ == "__main__":
    migrar_funcionarios('Planilla_MVD.xlsx')