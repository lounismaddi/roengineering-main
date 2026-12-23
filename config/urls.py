from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("calculateur/", include("ro_calculator.urls")),
    path("planning/", include("ro_planning.urls")),
    path("", include("pages.urls")),
]
