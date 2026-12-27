"""Client for Frankfurter's public reference-rate API."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


FRANKFURTER_API_URL = "https://api.frankfurter.dev/v2"
_CURRENCY_CODE = re.compile(r"^[A-Z]{3}$")
_ALLOWED_GROUPS = {None, "week", "month"}


class FrankfurterError(RuntimeError):
    """Raised when Frankfurter cannot supply a valid reference rate."""


@dataclass(frozen=True)
class ExchangeRate:
    observation_date: date
    base: str
    quote: str
    rate: Decimal


def _currency_code(value: str, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label} must be a three-letter ISO currency code.")
    code = value.upper()
    if not _CURRENCY_CODE.fullmatch(code):
        raise ValueError(f"{label} must be a three-letter ISO currency code.")
    return code


def fetch_frankfurter_rates(
    *,
    base: str,
    quotes: tuple[str, ...],
    start_date: date | None = None,
    end_date: date | None = None,
    group: str | None = None,
) -> list[ExchangeRate]:
    """Fetch latest or historical rates for one base and selected quote currencies."""
    base_code = _currency_code(base, "base")
    quote_codes = tuple(_currency_code(code, "quote") for code in quotes)
    if not quote_codes:
        raise ValueError("At least one quote currency is required.")
    if len(set(quote_codes)) != len(quote_codes):
        raise ValueError("Quote currencies must be unique.")
    if base_code in quote_codes:
        raise ValueError("The base currency cannot also be a quote currency.")
    if (start_date is None) != (end_date is None):
        raise ValueError("Both start_date and end_date are required for a time series.")
    if start_date is not None and end_date is not None and start_date > end_date:
        raise ValueError("start_date must not be later than end_date.")
    if group not in _ALLOWED_GROUPS:
        raise ValueError("group must be None, 'week', or 'month'.")
    if group is not None and start_date is None:
        raise ValueError("group can only be used with a time series.")

    parameters = {
        "base": base_code,
        "quotes": ",".join(quote_codes),
    }
    if start_date is not None and end_date is not None:
        parameters["from"] = start_date.isoformat()
        parameters["to"] = end_date.isoformat()
    if group is not None:
        parameters["group"] = group

    url = f"{FRANKFURTER_API_URL}/rates?{urlencode(parameters)}"
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "AlluroHydraulicsEngineering/1.0",
        },
    )
    try:
        with urlopen(request, timeout=10) as response:
            payload = json.loads(response.read())
    except HTTPError as exc:
        raise FrankfurterError(
            f"Frankfurter a répondu avec le statut HTTP {exc.code}."
        ) from exc
    except (URLError, TimeoutError) as exc:
        raise FrankfurterError(
            "Connexion à Frankfurter impossible. Vérifiez l’accès réseau et réessayez."
        ) from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise FrankfurterError("La réponse de Frankfurter n’est pas un JSON valide.") from exc

    if not isinstance(payload, list):
        raise FrankfurterError("La réponse de Frankfurter n’a pas le format attendu.")

    rates: list[ExchangeRate] = []
    for item in payload:
        if not isinstance(item, dict):
            raise FrankfurterError("Une ligne de taux Frankfurter est mal formée.")
        try:
            observation_date = date.fromisoformat(item["date"])
            response_base = _currency_code(item["base"], "base")
            response_quote = _currency_code(item["quote"], "quote")
            rate = Decimal(str(item["rate"]))
        except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
            raise FrankfurterError("Une ligne de taux Frankfurter est invalide.") from exc
        if (
            response_base != base_code
            or response_quote not in quote_codes
            or not rate.is_finite()
            or rate <= 0
        ):
            raise FrankfurterError("Une ligne de taux Frankfurter contient des valeurs invalides.")
        if (
            start_date is not None
            and end_date is not None
            and not start_date <= observation_date <= end_date
        ):
            continue
        rates.append(
            ExchangeRate(
                observation_date=observation_date,
                base=response_base,
                quote=response_quote,
                rate=rate,
            )
        )

    if not rates:
        raise FrankfurterError("Aucun taux n’est disponible pour la paire demandée.")
    return sorted(rates, key=lambda row: (row.quote, row.observation_date))


def convert_amount(amount: Decimal, exchange_rate: Decimal) -> Decimal:
    """Convert a nonnegative amount using a positive reference rate."""
    if not amount.is_finite() or amount < 0:
        raise ValueError("amount must be finite and nonnegative.")
    if not exchange_rate.is_finite() or exchange_rate <= 0:
        raise ValueError("exchange_rate must be finite and positive.")
    return amount * exchange_rate
