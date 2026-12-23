import logging
import smtplib

from django.conf import settings
from django.core.cache import cache
from django.core.mail import EmailMessage
from django.shortcuts import render
from django.utils.crypto import salted_hmac
from django.views.decorators.http import require_http_methods

from config.company import COMPANY_CONTACT
from .content import PROJECT_MANAGEMENT, SERVICE_PHASES
from .evm import calculate_evm
from .forms import ContactRequestForm, EVMInputForm

logger = logging.getLogger(__name__)

CONTACT_RATE_LIMIT = 5
CONTACT_RATE_WINDOW_SECONDS = 60 * 60

PROJECT_PHASES = (
    {
        "number": "01",
        "name": "Faisabilité",
        "description": "Étude du besoin, de la ressource et du site.",
    },
    {
        "number": "02",
        "name": "Conception",
        "description": "Procédé, hydraulique et interfaces techniques.",
    },
    {
        "number": "03",
        "name": "Achats",
        "description": "Préparation et analyse des consultations.",
    },
    {
        "number": "04",
        "name": "Réalisation",
        "description": "Suivi de l’exécution et des contrôles.",
    },
    {
        "number": "05",
        "name": "Mise en service",
        "description": "Essais, réglages et vérification des performances.",
    },
    {
        "number": "06",
        "name": "Exploitation",
        "description": "Suivi opérationnel et maintenance.",
    },
)


def home(request):
    return render(
        request,
        "pages/home.html",
        {
            "project_phases": PROJECT_PHASES,
        },
    )


def services(request):
    return render(
        request,
        "pages/services.html",
        {
            "service_phases": SERVICE_PHASES,
            "project_management": PROJECT_MANAGEMENT,
        },
    )


def osmosis(request):
    return render(request, "pages/osmosis.html")


def about(request):
    return render(request, "pages/about.html")


def methodology(request):
    return render(request, "pages/methodology.html")


@require_http_methods(["GET", "POST"])
def evm_dashboard(request):
    form = EVMInputForm(request.POST if request.method == "POST" else None)
    metrics = None
    if request.method == "POST" and form.is_valid():
        metrics = calculate_evm(
            planned_value=form.cleaned_data["planned_value"],
            earned_value=form.cleaned_data["earned_value"],
            actual_cost=form.cleaned_data["actual_cost"],
            warning_threshold=form.cleaned_data["warning_threshold"],
            target_threshold=form.cleaned_data["target_threshold"],
        )
    return render(
        request,
        "pages/evm.html",
        {
            "form": form,
            "metrics": metrics,
            "cost_unit": form.cleaned_data.get("cost_unit", "")
            if form.is_bound and form.is_valid()
            else form["cost_unit"].value(),
        },
    )


def contact_form_is_enabled():
    credentials_are_paired = bool(settings.EMAIL_HOST_USER) == bool(
        settings.EMAIL_HOST_PASSWORD
    )
    return all(
        (
            settings.CONTACT_FORM_ENABLED,
            settings.EMAIL_BACKEND
            == "django.core.mail.backends.smtp.EmailBackend",
            settings.EMAIL_HOST,
            settings.EMAIL_PORT,
            settings.DEFAULT_FROM_EMAIL,
            settings.EMAIL_USE_TLS != settings.EMAIL_USE_SSL,
            credentials_are_paired,
        )
    )


def _contact_rate_limit_key(request):
    remote_addr = request.META.get("REMOTE_ADDR", "")
    client_hash = salted_hmac("pages.contact-rate-limit", remote_addr).hexdigest()
    return f"contact-rate-limit:{client_hash}"


def _is_contact_rate_limited(request):
    cache_key = _contact_rate_limit_key(request)
    if cache.add(cache_key, 1, CONTACT_RATE_WINDOW_SECONDS):
        return False
    try:
        count = cache.incr(cache_key)
    except ValueError:
        cache.add(cache_key, 1, CONTACT_RATE_WINDOW_SECONDS)
        return False
    return count > CONTACT_RATE_LIMIT


def _contact_email_body(form):
    data = form.cleaned_data
    flow = data["permeate_flow_m3h"]
    flow_text = f"{flow} m³/h" if flow is not None else "Non précisé"
    phone = data["phone"] or "Non précisé"
    return (
        "Nouvelle demande de contact depuis le site Alluro.\n\n"
        f"Nom : {data['name']}\n"
        f"E-mail : {data['email']}\n"
        f"Téléphone : {phone}\n"
        f"Type de projet : {data['project_type']}\n"
        f"Débit souhaité : {flow_text}\n\n"
        f"Message :\n{data['message']}"
    )


@require_http_methods(["GET", "POST"])
def contact(request):
    form = ContactRequestForm(request.POST if request.method == "POST" else None)
    enabled = contact_form_is_enabled()
    sent = False
    service_error = ""
    response_status = 200

    if request.method == "POST":
        if not enabled:
            service_error = "Le formulaire n'est pas encore en service."
            response_status = 503
        elif not form.is_valid():
            response_status = 400
        elif _is_contact_rate_limited(request):
            service_error = (
                "La limite d’envoi est atteinte. Réessayez plus tard ou "
                "contactez-nous par e-mail ou téléphone."
            )
            response_status = 429
        else:
            email = EmailMessage(
                subject="Nouvelle demande de devis — Alluro Hydraulics Engineering",
                body=_contact_email_body(form),
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[COMPANY_CONTACT["email"]],
                reply_to=[form.cleaned_data["email"]],
            )
            try:
                sent = email.send(fail_silently=False) == 1
            except (OSError, smtplib.SMTPException):
                logger.exception("L’envoi de la demande de contact a échoué.")
                service_error = (
                    "L'envoi a échoué. Votre demande n'a pas été transmise. "
                    "Contactez-nous par e-mail ou téléphone."
                )
                response_status = 502
            if not sent and not service_error:
                logger.error("Le serveur SMTP n’a confirmé aucun envoi.")
                service_error = (
                    "L'envoi n'a pas été confirmé. Votre demande n'a pas été "
                    "transmise. Contactez-nous par e-mail ou téléphone."
                )
                response_status = 502

    response = render(
        request,
        "pages/contact.html",
        {
            "form": form,
            "contact_form_enabled": enabled,
            "sent": sent,
            "service_error": service_error,
        },
        status=response_status,
    )
    return response
