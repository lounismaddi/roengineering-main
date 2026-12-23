from django.urls import path

from . import views

app_name = "pages"

urlpatterns = [
    path("", views.home, name="home"),
    path("services/", views.services, name="services"),
    path("osmose-inverse/", views.osmosis, name="osmosis"),
    path("a-propos/", views.about, name="about"),
    path("methodologie-limites/", views.methodology, name="methodology"),
    path("pilotage/evm/", views.evm_dashboard, name="evm"),
    path("contact/", views.contact, name="contact"),
]
