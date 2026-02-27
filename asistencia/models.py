

from django.db import models
from django.contrib.auth.models import User


class Sede(models.Model):
    # id se crea automático si no lo defines
    nombre_sede = models.CharField(max_length=100)

    class Meta:
        managed = False  # <--- IMPORTANTE
        db_table = 'sedes' # El nombre exacto que tiene en MySQL
        verbose_name_plural = "Sedes"

    def __str__(self):
        return self.nombre_sede

class Funcionario(models.Model):
    # Vinculamos con el usuario de sistema (el que se loguea)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    
    # Campos de la tabla de MySQL
    cedula = models.CharField(max_length=20, unique=True)
    Nfunc = models.BigIntegerField(max_length=20, blank=True, null=True)
    estado=models.CharField(max_length=10,null=False)
    dir=models.CharField(max_length=20)
    nombreApellido=models.CharField(max_length=150)
    cargo = models.CharField(max_length=50, blank=True)
    sede_id = models.IntegerField(max_length=11)
    nomDIR=models.CharField(max_length=50)
    fechaIngreso=models.CharField(max_length=20)
    fechaEgreso=models.CharField(max_length=20,null=True, blank=True)
    lugartrabajo=models.CharField(max_length=100)
    finContrato=models.CharField(max_length=20)
    sSalud=models.CharField(max_length=10)
    salNominal=models.CharField(max_length=50)
    programa=models.CharField(max_length=50, blank=True)
    obs=models.CharField(max_length=100, blank=True)
    residencia=models.CharField(max_length=200)
    tipo_horario=models.CharField(max_length=10)
    hora_entrada_lj = models.TimeField("Entrada L-J", null=True, blank=True)
    hora_entrada_lv = models.TimeField("Entrada L-V", null=True, blank=True)
    hora_entrada_s = models.TimeField("Entrada Sáb", null=True, blank=True)
    hora_entrada_v = models.TimeField("Entrada Vac", null=True, blank=True)
    
    hora_salida_lj = models.TimeField("Salida L-J", null=True, blank=True)
    hora_salida_lv = models.TimeField("Salida L-V", null=True, blank=True)
    hora_salida_s = models.TimeField("Salida Sáb", null=True, blank=True)
    hora_salida_v = models.TimeField("Salida Vac", null=True, blank=True)
    adendas=models.CharField(max_length=30,null=True, blank=True)
    tipoPago=models.CharField(max_length=10,null=True, blank=True)
    codBaja=models.CharField(max_length=10,null=True, blank=True)
    nacimiento=models.CharField(max_length=20,null=True, blank=True)
    

    class Meta:
        db_table = 'funcionarios'  

    def __str__(self):
        return f"{self.cedula} - {self.user.first_name}"

class Ubicacion(models.Model):
    nombre = models.CharField(max_length=100, help_text="Ej: Sede Maldonado, Sede Paysandú, Campus, Maldonado-Cultura, etc")
    # Usamos un identificador unico para el QR, asi no exponemos el ID de la base de datos
    codigo_qr = models.CharField(max_length=50, unique=True, help_text="Código único que irá en el QR")
    
    # Georreferencia
    latitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    radio_permitido = models.IntegerField(default=50, help_text="Metros de distancia permitidos para marcar")

    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre

class RegistroAsistencia(models.Model):
    TIPO_MARCACION = [
        ('ENTRADA', 'Entrada'),
        ('SALIDA', 'Salida'),
    ]

    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    ubicacion = models.ForeignKey(Ubicacion, on_delete=models.PROTECT)
    fecha_hora = models.DateTimeField(auto_now_add=True)
    tipo = models.CharField(max_length=10, choices=TIPO_MARCACION, default='ENTRADA')
    
    # Guardamos desde dónde marcó la persona para auditoría (opcional pero recomendado)
    latitud_marcada = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitud_marcada = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    foto_evidencia = models.ImageField(
        upload_to='asistencias/%Y/%m/', 
        null=True, 
        blank=True, 
        verbose_name="Foto de la Lista"
    )
    def __str__(self):
        return f"{self.usuario.username} - {self.tipo} en {self.ubicacion.nombre} ({self.fecha_hora})"
