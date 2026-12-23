from django.urls import path

from . import views

app_name = "ro_planning"

urlpatterns = [
    path("", views.schedule, name="schedule"),
    path("simulation-3d/", views.simulation_3d, name="simulation_3d"),
]
