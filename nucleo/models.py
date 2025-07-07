from django.db import models

class Inmobiliaria(models.Model):
    nombre_comercial = models.CharField(max_length=255)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre_comercial

class Usuario(models.Model):
    inmobiliaria = models.ForeignKey(Inmobiliaria, on_delete=models.CASCADE)
    nombre = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)

    def __str__(self):
        return self.nombre

class Propiedad(models.Model):
    inmobiliaria = models.ForeignKey(Inmobiliaria, on_delete=models.CASCADE)
    nombre_propiedad = models.CharField(max_length=255)
    direccion = models.CharField(max_length=255, blank=True, null=True)
    tipo = models.CharField(max_length=50, blank=True, null=True)
    capacidad = models.IntegerField(blank=True, null=True)
    notas = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nombre_propiedad

class Alquiler(models.Model):
    ESTADO_CHOICES = [
        ('Reservado', 'Reservado'),
        ('Confirmado', 'Confirmado'),
        ('Cancelado', 'Cancelado'),
    ]
    propiedad = models.ForeignKey(Propiedad, on_delete=models.CASCADE)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    nombre_inquilino = models.CharField(max_length=255, blank=True, null=True)
    telefono_inquilino = models.CharField(max_length=50, blank=True, null=True)
    monto = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    estado = models.CharField(max_length=50, choices=ESTADO_CHOICES, blank=True, null=True)

    def __str__(self):
        return f"{self.propiedad.nombre_propiedad} - {self.fecha_inicio} al {self.fecha_fin}"