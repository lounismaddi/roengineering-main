from django.core import signing
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django.views.decorators.http import require_GET

from .calculations import ROCalculationResult, calculate_screening
from .forms import CalculatorInputForm
from .reporting import build_calculation_pdf, build_report_url, load_report_inputs
from .simulation import build_planning_context_url, build_simulation_url

COMPARISON_SESSION_KEY = "ro_calculator_comparison"
MAX_COMPARISON_CASES = 3


def _comparison_entry(label: str, result: ROCalculationResult) -> dict[str, str | int]:
    return {
        "label": label,
        "permeate_flow_m3h": f"{result.permeate_flow_m3h:.2f}",
        "recovery_percent": f"{result.recovery_percent:.2f}",
        "concentrate_flow_m3h": f"{result.concentrate_flow_m3h:.2f}",
        "element_count": result.element_count,
        "estimated_pressure_vessel_count": (
            result.estimated_pressure_vessel_count
            if result.estimated_pressure_vessel_count is not None
            else "—"
        ),
        "pump_electrical_power_kw": f"{result.pump_electrical_power_kw:.2f}",
        "specific_energy_kwh_m3": f"{result.specific_energy_kwh_m3:.3f}",
    }


@require_http_methods(["GET", "POST"])
def calculator(request):
    comparison_notice = ""
    if request.method == "POST" and request.POST.get("action") == "clear_comparison":
        request.session.pop(COMPARISON_SESSION_KEY, None)
        form = CalculatorInputForm()
    else:
        form = CalculatorInputForm(
            request.POST if request.method == "POST" else None
        )
    result = None
    inputs = None

    if (
        request.method == "POST"
        and request.POST.get("action") != "clear_comparison"
        and form.is_valid()
    ):
        inputs = form.to_calculation_inputs()
        result = calculate_screening(inputs)
        if request.POST.get("action") == "compare":
            comparison_cases = request.session.get(COMPARISON_SESSION_KEY, [])
            if not isinstance(comparison_cases, list):
                comparison_cases = []
            if len(comparison_cases) >= MAX_COMPARISON_CASES:
                comparison_cases = comparison_cases[-(MAX_COMPARISON_CASES - 1) :]
                comparison_notice = (
                    "La comparaison est limitée à trois cas; le cas le plus ancien a été remplacé."
                )
            comparison_cases.append(
                _comparison_entry(
                    f"Scénario {len(comparison_cases) + 1}",
                    result,
                )
            )
            request.session[COMPARISON_SESSION_KEY] = comparison_cases

    context = {
        "form": form,
        "result": result,
        "simulation_url": build_simulation_url(result) if result else "",
        "planning_url": (
            build_planning_context_url(request, inputs, result)
            if inputs is not None and result is not None
            else ""
        ),
        "report_url": build_report_url(request, inputs) if inputs else "",
        "comparison_cases": request.session.get(COMPARISON_SESSION_KEY, []),
        "comparison_notice": comparison_notice,
    }
    if request.headers.get("HX-Request") == "true":
        return render(request, "ro_calculator/_calculator_widget.html", context)
    return render(request, "ro_calculator/calculator.html", context)


@require_GET
def calculation_report(request):
    try:
        inputs = load_report_inputs(request, request.GET.get("token", ""))
        result = calculate_screening(inputs)
        pdf = build_calculation_pdf(inputs, result)
    except (
        signing.BadSignature,
        signing.SignatureExpired,
        TypeError,
        ValueError,
    ):
        return HttpResponse(
            "Ce rapport a expiré ou ses données ne sont pas valides. "
            "Recalculez l’estimation pour en générer un nouveau.",
            status=400,
            content_type="text/plain; charset=utf-8",
        )

    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = (
        'attachment; filename="estimation-ro-alluro.pdf"'
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response
