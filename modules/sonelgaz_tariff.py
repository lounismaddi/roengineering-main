"""Reference Sonelgaz HTA tariffs transcribed from the supplied CREG document."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Mapping


TARIFF_DECISION = "CREG D/22-15/CD du 29 décembre 2015"
TARIFF_EFFECTIVE_DATE = date(2016, 1, 1)
HTA_SCOPE_MAX_POWER_KW = Decimal("15000")
REACTIVE_MALUS_DZD_KVARH = Decimal("0.4553")
REACTIVE_BONUS_DZD_KVARH = Decimal("0.0911")


@dataclass(frozen=True)
class HtaTariff:
    code: str
    label: str
    energy_rates_dzd_kwh: Mapping[str, Decimal]
    pmd_rate_dzd_kw_month: Decimal
    pma_rate_dzd_kw_month: Decimal
    fixed_charge_dzd_month: Decimal


HTA_TARIFFS = {
    "41": HtaTariff(
        code="41",
        label="Tarif 41 · Pointe / Pleines / Nuit",
        energy_rates_dzd_kwh={
            "Pointe": Decimal("8.7202"),
            "Pleines": Decimal("1.9376"),
            "Nuit": Decimal("1.0240"),
        },
        pmd_rate_dzd_kw_month=Decimal("25.85"),
        pma_rate_dzd_kw_month=Decimal("116.15"),
        fixed_charge_dzd_month=Decimal("38673.35"),
    ),
    "42": HtaTariff(
        code="42",
        label="Tarif 42 · Pointe / Hors pointe",
        energy_rates_dzd_kwh={
            "Pointe": Decimal("8.7202"),
            "Hors pointe": Decimal("1.8064"),
        },
        pmd_rate_dzd_kw_month=Decimal("38.70"),
        pma_rate_dzd_kw_month=Decimal("180.58"),
        fixed_charge_dzd_month=Decimal("515.65"),
    ),
    "43": HtaTariff(
        code="43",
        label="Tarif 43 · Nuit / Jour",
        energy_rates_dzd_kwh={
            "Nuit": Decimal("1.0240"),
            "Jour": Decimal("4.2830"),
        },
        pmd_rate_dzd_kw_month=Decimal("38.70"),
        pma_rate_dzd_kw_month=Decimal("154.56"),
        fixed_charge_dzd_month=Decimal("515.65"),
    ),
    "44": HtaTariff(
        code="44",
        label="Tarif 44 · Poste unique",
        energy_rates_dzd_kwh={"Poste unique": Decimal("3.7562")},
        pmd_rate_dzd_kw_month=Decimal("38.70"),
        pma_rate_dzd_kw_month=Decimal("180.58"),
        fixed_charge_dzd_month=Decimal("515.65"),
    ),
}


@dataclass(frozen=True)
class SonelgazBill:
    active_energy_kwh: Decimal
    active_energy_cost_dzd: Decimal
    pmd_charge_dzd: Decimal
    pma_charge_dzd: Decimal
    fixed_charge_dzd: Decimal
    reactive_adjustment_dzd: Decimal
    total_dzd: Decimal


def _nonnegative_decimal(name: str, value: Decimal | float | int) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite nonnegative number.")
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite nonnegative number.") from exc
    if not result.is_finite() or result < 0:
        raise ValueError(f"{name} must be a finite nonnegative number.")
    return result


def default_period_shares_percent(tariff_code: str) -> dict[str, int]:
    """Return a neutral integer allocation; actual shares should come from metering."""
    try:
        tariff = HTA_TARIFFS[tariff_code]
    except KeyError as exc:
        raise ValueError(f"Unknown HTA tariff: {tariff_code}.") from exc
    periods = list(tariff.energy_rates_dzd_kwh)
    share = (Decimal("100") / Decimal(len(periods))).quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP,
    )
    shares = [int(share)] * len(periods)
    shares[-1] = 100 - sum(shares[:-1])
    return {periods[index]: shares[index] for index in range(len(periods))}


def distribute_energy_by_shares(
    total_energy_kwh: Decimal | float | int,
    shares_percent: Mapping[str, Decimal | float | int],
) -> dict[str, Decimal]:
    """Allocate monthly active energy across tariff periods by user-entered shares."""
    total = _nonnegative_decimal("total_energy_kwh", total_energy_kwh)
    if not shares_percent:
        raise ValueError("At least one tariff-period share is required.")
    shares = {
        period: _nonnegative_decimal(f"share[{period}]", value)
        for period, value in shares_percent.items()
    }
    if abs(sum(shares.values(), Decimal("0")) - Decimal("100")) > Decimal("0.01"):
        raise ValueError("Tariff-period shares must add up to 100 %.")
    return {
        period: total * share / Decimal("100")
        for period, share in shares.items()
    }


def estimate_reactive_energy_kvarh(
    active_energy_kwh: Decimal | float | int,
    power_factor: Decimal | float | int,
) -> Decimal:
    """Estimate reactive energy from active energy and a lagging power factor."""
    active = _nonnegative_decimal("active_energy_kwh", active_energy_kwh)
    factor = _nonnegative_decimal("power_factor", power_factor)
    if factor <= 0 or factor > 1:
        raise ValueError("power_factor must be greater than 0 and at most 1.")
    ratio = Decimal("1") / (factor * factor) - Decimal("1")
    return active * ratio.sqrt()


def calculate_sonelgaz_bill(
    *,
    tariff_code: str,
    energy_kwh_by_period: Mapping[str, Decimal | float | int],
    pmd_kw: Decimal | float | int,
    pma_kw: Decimal | float | int,
    reactive_energy_kvarh: Decimal | float | int = Decimal("0"),
) -> SonelgazBill:
    """Estimate one month's HTA bill before taxes using the supplied tariff table."""
    try:
        tariff = HTA_TARIFFS[tariff_code]
    except KeyError as exc:
        raise ValueError(f"Unknown HTA tariff: {tariff_code}.") from exc
    if set(energy_kwh_by_period) != set(tariff.energy_rates_dzd_kwh):
        raise ValueError("Energy profile must contain exactly the selected tariff periods.")
    energy_profile = {
        period: _nonnegative_decimal(f"energy_kwh_by_period[{period}]", value)
        for period, value in energy_kwh_by_period.items()
    }
    pmd = _nonnegative_decimal("pmd_kw", pmd_kw)
    pma = _nonnegative_decimal("pma_kw", pma_kw)
    reactive = _nonnegative_decimal("reactive_energy_kvarh", reactive_energy_kvarh)
    if max(pmd, pma) > HTA_SCOPE_MAX_POWER_KW:
        raise ValueError("Le barème fourni s’applique jusqu’à 15 000 kW.")

    active_energy_kwh = sum(energy_profile.values(), Decimal("0"))
    active_energy_cost = sum(
        (
            energy_profile[period] * tariff.energy_rates_dzd_kwh[period]
            for period in energy_profile
        ),
        Decimal("0"),
    )
    reactive_balance = reactive - Decimal("0.5") * active_energy_kwh
    if reactive_balance > 0:
        reactive_adjustment = reactive_balance * REACTIVE_MALUS_DZD_KVARH
    elif reactive_balance < 0:
        reactive_adjustment = reactive_balance * REACTIVE_BONUS_DZD_KVARH
    else:
        reactive_adjustment = Decimal("0")
    pmd_charge = pmd * tariff.pmd_rate_dzd_kw_month
    pma_charge = pma * tariff.pma_rate_dzd_kw_month
    total = (
        active_energy_cost
        + pmd_charge
        + pma_charge
        + tariff.fixed_charge_dzd_month
        + reactive_adjustment
    )
    return SonelgazBill(
        active_energy_kwh=active_energy_kwh,
        active_energy_cost_dzd=active_energy_cost,
        pmd_charge_dzd=pmd_charge,
        pma_charge_dzd=pma_charge,
        fixed_charge_dzd=tariff.fixed_charge_dzd_month,
        reactive_adjustment_dzd=reactive_adjustment,
        total_dzd=total,
    )
