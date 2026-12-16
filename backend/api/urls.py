from django.urls import path
from django.http import HttpResponse 
from . import views
def health(request):                      # import-ku keezha serunga
    return HttpResponse("ok")
urlpatterns = [
    path("upload/", views.upload),
    path("ask/", views.ask),
    path("usage/", views.usage_view), 
    path("health/", health),   
]