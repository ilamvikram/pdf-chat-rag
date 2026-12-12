from django.urls import path
from . import views

urlpatterns = [
    path("upload/", views.upload),
    path("ask/", views.ask),
    path("usage/", views.usage_view), 
]