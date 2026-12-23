from django.urls import path

from . import views

app_name = "ro_calculator"

urlpatterns = [
    path("rapport/", views.calculation_report, name="report"),
    path("", views.calculator, name="calculator"),
]
