from django.http import HttpResponse

def pagina_inicio(request):
    return HttpResponse("<h1>¡El backend de Syneia está funcionando!</h1>")