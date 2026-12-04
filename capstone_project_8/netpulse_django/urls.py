"""Root routes for Django Admin and the NetPulse application."""

from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("devices.urls")),
]
