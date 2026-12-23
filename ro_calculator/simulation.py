from dataclasses import fields
from decimal import Decimal, InvalidOperation
import secrets
from typing import Any
from urllib.parse import urlencode

from django.core import signing
from django.urls import reverse

from .calculations import ROCalculationInputs, ROCalculationResult

CALCULATION_SNAPSHOT_SALT = "ro_calculator.simulation_result"
CALCULATION_SNAPSHOT_MAX_AGE_SECONDS = 24 * 60 * 60
PLANNING_CONTEXT_SESSION_KEY = "ro_planning_calculation_context"
PLANNING_CONTEXT_TOKEN_SALT = "ro_planning.calculation_context"

_DECIMAL_FIELDS = {
    "permeate_flow_m3h",
    "recovery_percent",
    "feed_flow_m3h",
    "concentrate_flow_m3h",
    "average_flux_lmh",
    "pump_electrical_power_kw",
    "specific_energy_kwh_m3",
    "concentrate_tds_mg_l",
    "feed_ideal_osmotic_pressure_bar",
    "ionic_charge_balance_error_percent",
}
_OPTIONAL_DECIMAL_FIELDS = {
    "concentrate_tds_mg_l",
    "feed_ideal_osmotic_pressure_bar",
    "ionic_charge_balance_error_percent",
}
_REQUIRED_FIELDS = (_DECIMAL_FIELDS | {"element_count"}) | {
    "estimated_pressure_vessel_count"
}
_ADDED_SNAPSHOT_FIELDS = {
    "feed_ideal_osmotic_pressure_bar",
    "ionic_charge_balance_error_percent",
    "estimated_pressure_vessel_count",
}
_LEGACY_REQUIRED_FIELDS = _REQUIRED_FIELDS - _ADDED_SNAPSHOT_FIELDS
_POSITIVE_FIELDS = _DECIMAL_FIELDS - _OPTIONAL_DECIMAL_FIELDS


def build_simulation_url(result: ROCalculationResult) -> str:
    snapshot: dict[str, str | int | None] = {
        "permeate_flow_m3h": f"{result.permeate_flow_m3h:.2f}",
        "recovery_percent": f"{result.recovery_percent:.2f}",
        "feed_flow_m3h": f"{result.feed_flow_m3h:.2f}",
        "concentrate_flow_m3h": f"{result.concentrate_flow_m3h:.2f}",
        "element_count": result.element_count,
        "average_flux_lmh": f"{result.average_flux_lmh:.2f}",
        "pump_electrical_power_kw": f"{result.pump_electrical_power_kw:.2f}",
        "specific_energy_kwh_m3": f"{result.specific_energy_kwh_m3:.3f}",
        "concentrate_tds_mg_l": (
            f"{result.concentrate_tds_mg_l:.1f}"
            if result.concentrate_tds_mg_l is not None
            else None
        ),
        "estimated_pressure_vessel_count": result.estimated_pressure_vessel_count,
        "feed_ideal_osmotic_pressure_bar": (
            f"{result.feed_ideal_osmotic_pressure_bar:.3f}"
            if result.feed_ideal_osmotic_pressure_bar is not None
            else None
        ),
        "ionic_charge_balance_error_percent": (
            f"{result.ionic_charge_balance_error_percent:.2f}"
            if result.ionic_charge_balance_error_percent is not None
            else None
        ),
    }
    token = signing.dumps(snapshot, salt=CALCULATION_SNAPSHOT_SALT, compress=True)
    query = urlencode({"calculation": token})
    return f"{reverse('ro_planning:simulation_3d')}?{query}"


def build_planning_context_url(
    request,
    inputs: ROCalculationInputs,
    result: ROCalculationResult,
) -> str:
    nonce = secrets.token_urlsafe(32)
    request.session[PLANNING_CONTEXT_SESSION_KEY] = {
        "nonce": nonce,
        "inputs": {
            field.name: (
                str(value) if isinstance(value, Decimal) else value
            )
            for field in fields(inputs)
            if (value := getattr(inputs, field.name)) is not None
        },
        "results": {
            field.name: (
                str(value) if isinstance(value, Decimal) else value
            )
            for field in fields(result)
            if (value := getattr(result, field.name)) is not None
        },
    }
    token = signing.dumps(
        {"nonce": nonce},
        salt=PLANNING_CONTEXT_TOKEN_SALT,
        compress=True,
    )
    return (
        f"{reverse('ro_planning:schedule')}?"
        f"{urlencode({'calculation': token})}"
    )


def load_planning_context(request, token: str) -> dict[str, dict[str, str | int]]:
    payload = signing.loads(
        token,
        salt=PLANNING_CONTEXT_TOKEN_SALT,
        max_age=CALCULATION_SNAPSHOT_MAX_AGE_SECONDS,
    )
    stored_context = request.session.get(PLANNING_CONTEXT_SESSION_KEY)
    if (
        not isinstance(payload, dict)
        or set(payload) != {"nonce"}
        or not isinstance(payload["nonce"], str)
        or not isinstance(stored_context, dict)
        or not isinstance(stored_context.get("nonce"), str)
        or not secrets.compare_digest(stored_context["nonce"], payload["nonce"])
    ):
        raise ValueError("Le contexte de calcul n’est plus disponible.")

    inputs = stored_context.get("inputs")
    results = stored_context.get("results")
    if not isinstance(inputs, dict) or not isinstance(results, dict):
        raise ValueError("Le contexte de calcul est incomplet.")
    return {"inputs": inputs, "results": results}


def load_simulation_snapshot(token: str) -> dict[str, Any]:
    snapshot = signing.loads(
        token,
        salt=CALCULATION_SNAPSHOT_SALT,
        max_age=CALCULATION_SNAPSHOT_MAX_AGE_SECONDS,
    )
    if not isinstance(snapshot, dict) or set(snapshot) not in (
        _LEGACY_REQUIRED_FIELDS,
        _REQUIRED_FIELDS,
    ):
        raise ValueError("Le résultat de calcul associé n’a pas le format attendu.")

    for field in _DECIMAL_FIELDS:
        value = snapshot.get(field)
        if field in _OPTIONAL_DECIMAL_FIELDS and value is None:
            continue
        if field not in snapshot:
            raise ValueError("Le résultat associé est incomplet.")
        if not isinstance(value, str):
            raise ValueError("Une valeur du résultat associé n’est pas valide.")
        try:
            number = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError("Une valeur du résultat associé n’est pas valide.") from exc
        if not number.is_finite():
            raise ValueError("Une valeur du résultat associé n’est pas finie.")
        if field in _POSITIVE_FIELDS and number <= 0:
            raise ValueError("Une valeur du résultat associé doit être positive.")
        if field in _OPTIONAL_DECIMAL_FIELDS and number < 0:
            raise ValueError("Une valeur facultative associée ne peut pas être négative.")

    if (
        not isinstance(snapshot["element_count"], int)
        or isinstance(snapshot["element_count"], bool)
        or snapshot["element_count"] < 1
    ):
        raise ValueError("Le nombre d’éléments associé n’est pas valide.")

    vessel_count = snapshot.get("estimated_pressure_vessel_count")
    if vessel_count is not None and (
        not isinstance(vessel_count, int)
        or isinstance(vessel_count, bool)
        or vessel_count < 1
    ):
        raise ValueError("Le nombre de tubes associé n’est pas valide.")

    return snapshot
