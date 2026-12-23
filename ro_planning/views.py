import logging
from datetime import date

from django.conf import settings
from django.core import signing
from django.core.cache import cache
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.crypto import salted_hmac
from django.views.decorators.http import require_http_methods
from pydantic import ValidationError

from ro_calculator.simulation import (
    load_planning_context,
    load_simulation_snapshot,
)

from .forms import PlanningRequestForm
from .gemini_service import (
    GeminiGenerationError,
    generate_ro_analysis,
    generate_schedule_proposal,
)
from .schedule import SchedulePlan, compile_schedule
from .schemas import ROAnalysis, ScheduleProposal
from .xer_export import XerExportError, build_xer_bytes, build_xer_filename
logger = logging.getLogger(__name__)

PLANNING_RATE_LIMIT = 3
PLANNING_RATE_WINDOW_SECONDS = 60 * 60
PREVIEW_TOKEN_MAX_AGE_SECONDS = 15 * 60
PREVIEW_TOKEN_SALT = "ro_planning.schedule_preview"


def planning_is_enabled() -> bool:
    return settings.GEMINI_PLANNING_ENABLED and bool(settings.GEMINI_API_KEY)


def _rate_limit_key(request) -> str:
    remote_addr = request.META.get("REMOTE_ADDR", "")
    client_hash = salted_hmac("ro_planning.gemini-rate-limit", remote_addr).hexdigest()
    return f"ro-planning-rate-limit:{client_hash}"


def _generation_rate_limited(request) -> bool:
    key = _rate_limit_key(request)
    if cache.add(key, 1, PLANNING_RATE_WINDOW_SECONDS):
        return False
    try:
        count = cache.incr(key)
    except ValueError:
        cache.add(key, 1, PLANNING_RATE_WINDOW_SECONDS)
        return False
    return count > PLANNING_RATE_LIMIT


def _new_preview_token(
    *,
    project_name: str,
    start_date: date,
    working_days_per_week: int,
    proposal: ScheduleProposal,
    plan: SchedulePlan,
) -> str:
    return signing.dumps(
        {
            "project_name": project_name,
            "start_date": start_date.isoformat(),
            "working_days_per_week": working_days_per_week,
            "project_code": plan.project_code,
            "id_base": plan.id_base,
            "proposal": proposal.model_dump(mode="json"),
        },
        salt=PREVIEW_TOKEN_SALT,
        compress=True,
    )


def _plan_from_preview_token(token: str) -> SchedulePlan:
    data = signing.loads(
        token,
        salt=PREVIEW_TOKEN_SALT,
        max_age=PREVIEW_TOKEN_MAX_AGE_SECONDS,
    )
    proposal = ScheduleProposal.model_validate(data["proposal"])
    return compile_schedule(
        project_name=data["project_name"],
        start_date=date.fromisoformat(data["start_date"]),
        working_days_per_week=data["working_days_per_week"],
        proposal=proposal,
        project_code=data["project_code"],
        id_base=data["id_base"],
    )


def _preview_context(
    *,
    form: PlanningRequestForm,
    enabled: bool,
    plan: SchedulePlan | None = None,
    preview_token: str = "",
    error_message: str = "",
    analysis: ROAnalysis | None = None,
    calculation_context: dict[str, dict[str, str | int]] | None = None,
) -> dict[str, object]:
    return {
        "form": form,
        "planning_enabled": enabled,
        "plan": plan,
        "preview_token": preview_token,
        "error_message": error_message,
        "analysis": analysis,
        "calculation_context": calculation_context,
    }


@require_http_methods(["GET", "POST"])
def schedule(request):
    calculation_token = (
        request.POST.get("calculation_context_token", "")
        if request.method == "POST"
        else request.GET.get("calculation", "")
    )
    require_schedule = (
        request.method != "POST"
        or request.POST.get("action") == "generate"
    )
    form = PlanningRequestForm(
        request.POST if request.method == "POST" else None,
        initial={"calculation_context_token": calculation_token},
        require_schedule=require_schedule,
    )
    enabled = planning_is_enabled()
    error_message = ""
    response_status = 200
    calculation_context = None

    if calculation_token:
        try:
            calculation_context = load_planning_context(
                request,
                calculation_token,
            )
            if request.method == "GET":
                form.initial["permeate_flow_m3h"] = calculation_context[
                    "inputs"
                ].get("permeate_flow_m3h", "")
        except (
            signing.BadSignature,
            signing.SignatureExpired,
            KeyError,
            TypeError,
            ValueError,
        ):
            error_message = (
                "Le contexte du calculateur a expiré ou n’est plus disponible. "
                "Relancez le calcul RO pour le transmettre à Gemini."
            )
            response_status = 400

    if request.method == "POST":
        if response_status == 400:
            pass
        elif not enabled:
            error_message = (
                "La génération Gemini n’est pas activée ou sa configuration "
                "serveur est incomplète."
            )
            response_status = 503
        elif request.POST.get("action") == "analyze":
            if not form.is_valid():
                response_status = 400
            elif _generation_rate_limited(request):
                error_message = (
                    "La limite de trois générations Gemini par heure est "
                    "atteinte. Réessayez plus tard."
                )
                response_status = 429
            else:
                try:
                    analysis = generate_ro_analysis(
                        project_name=form.cleaned_data["project_name"],
                        project_context=form.cleaned_data["project_context"],
                        permeate_flow_m3h=(
                            str(form.cleaned_data["permeate_flow_m3h"])
                            if form.cleaned_data["permeate_flow_m3h"] is not None
                            else None
                        ),
                        calculation_context=calculation_context,
                    )
                    return render(
                        request,
                        "ro_planning/schedule.html",
                        _preview_context(
                            form=form,
                            enabled=enabled,
                            analysis=analysis,
                            calculation_context=calculation_context,
                        ),
                    )
                except (GeminiGenerationError, ValidationError, ValueError):
                    logger.exception("L’analyse Gemini du projet RO a échoué.")
                    error_message = (
                        "Gemini n’a pas pu produire une analyse exploitable. "
                        "Aucun dimensionnement n’a été validé; vérifiez les "
                        "données et réessayez."
                    )
                    response_status = 502
        elif request.POST.get("action") == "generate":
            if not form.is_valid():
                response_status = 400
            elif _generation_rate_limited(request):
                error_message = (
                    "La limite de trois générations par heure est atteinte. "
                    "Réessayez plus tard."
                )
                response_status = 429
            else:
                try:
                    proposal = generate_schedule_proposal(
                        project_name=form.cleaned_data["project_name"],
                        start_date=form.cleaned_data["start_date"].isoformat(),
                        working_days_per_week=int(
                            form.cleaned_data["working_days_per_week"]
                        ),
                        permeate_flow_m3h=(
                            str(form.cleaned_data["permeate_flow_m3h"])
                            if form.cleaned_data["permeate_flow_m3h"] is not None
                            else None
                        ),
                        project_context=form.cleaned_data["project_context"],
                    )
                    plan = compile_schedule(
                        project_name=form.cleaned_data["project_name"],
                        start_date=form.cleaned_data["start_date"],
                        working_days_per_week=int(
                            form.cleaned_data["working_days_per_week"]
                        ),
                        proposal=proposal,
                    )
                    preview_token = _new_preview_token(
                        project_name=form.cleaned_data["project_name"],
                        start_date=form.cleaned_data["start_date"],
                        working_days_per_week=int(
                            form.cleaned_data["working_days_per_week"]
                        ),
                        proposal=proposal,
                        plan=plan,
                    )
                    return render(
                        request,
                        "ro_planning/schedule.html",
                        _preview_context(
                            form=form,
                            enabled=enabled,
                            plan=plan,
                            preview_token=preview_token,
                            calculation_context=calculation_context,
                        ),
                    )
                except (GeminiGenerationError, ValidationError, ValueError):
                    logger.exception("La génération du planning RO a échoué.")
                    error_message = (
                        "Gemini n’a pas pu produire un planning exploitable. "
                        "Aucun fichier n’a été généré; vérifiez les données "
                        "et la configuration puis réessayez."
                    )
                    response_status = 502
        elif request.POST.get("action") == "download":
            preview_token = request.POST.get("preview_token", "")
            try:
                plan = _plan_from_preview_token(preview_token)
                xer_file = build_xer_bytes(plan)
            except (
                signing.BadSignature,
                signing.SignatureExpired,
                KeyError,
                TypeError,
                ValueError,
                ValidationError,
                XerExportError,
            ):
                logger.exception("La validation du brouillon XER a échoué.")
                error_message = (
                    "Le brouillon a expiré ou n’est pas valide. "
                    "Générez un nouveau planning."
                )
                response_status = 400
            else:
                response = HttpResponse(
                    xer_file,
                    content_type="application/octet-stream",
                )
                response["Content-Disposition"] = (
                    f'attachment; filename="{build_xer_filename(plan.project_name)}"'
                )
                return response
        else:
            error_message = "Action de planning inconnue."
            response_status = 400

    return render(
        request,
        "ro_planning/schedule.html",
        _preview_context(
            form=form,
            enabled=enabled,
            error_message=error_message,
            calculation_context=calculation_context,
        ),
        status=response_status,
    )


def simulation_3d(request):
    calculation_result = None
    calculation_error = ""
    response_status = 200
    token = request.GET.get("calculation", "")

    if token:
        try:
            calculation_result = load_simulation_snapshot(token)
        except (signing.BadSignature, ValueError):
            calculation_error = (
                "Le résultat associé a expiré ou n’est pas valide. "
                "Recalculez l’estimation puis ouvrez à nouveau la simulation 3D."
            )
            response_status = 400

    return render(
        request,
        "ro_planning/simulation_3d.html",
        {
            "calculation_result": calculation_result,
            "calculation_error": calculation_error,
        },
        status=response_status,
    )
