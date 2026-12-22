from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

from promos.views import verification_key

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz/", lambda r: JsonResponse({"status": "ok", "project": "pervy-skidochny"})),
    path("api/v1/", include("promos.api_urls")),
    path("go/", include("promos.go_urls")),
    path("<str:key>.txt", verification_key, name="verification-key"),
]
