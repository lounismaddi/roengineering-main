"""Scenario-based EVM, risk scoring, and lightweight HSE indicators."""

from dataclasses import dataclass
from datetime import date, timedelta
import math


@dataclass(frozen=True)
class EVMPoint:
    day: date
    planned_value: float
    earned_value: float
    actual_cost: float


@dataclass(frozen=True)
class EVMScenario:
    spi: float
    cpi: float
    eac: float | None
    simulated_planned_value: float
    projected_finish: date | None
    points: tuple[EVMPoint, ...]


@dataclass(frozen=True)
class RiskAssessment:
    probability: int
    impact: int
    score: int
    status: str


@dataclass(frozen=True)
class SDIStatus:
    status: str
    description: str


def _finite(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number.")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")


def calculate_risk_score(probability: int, impact: int) -> RiskAssessment:
    """Score a 1–5 probability/impact matrix; bands are project-screening bands."""
    for name, value in (("probability", probability), ("impact", impact)):
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
            raise ValueError(f"{name} must be an integer from 1 to 5.")
    score = probability * impact
    status = "green" if score <= 4 else "orange" if score <= 12 else "red"
    return RiskAssessment(probability, impact, score, status)


def assess_sdi15(
    value: float,
    *,
    warning_limit: float = 3.0,
    critical_limit: float = 5.0,
) -> SDIStatus:
    """Compare SDI15 to user-visible screening thresholds, not a guarantee."""
    for name, item in (
        ("value", value),
        ("warning_limit", warning_limit),
        ("critical_limit", critical_limit),
    ):
        _finite(name, item)
    if value < 0 or warning_limit < 0 or critical_limit <= warning_limit:
        raise ValueError("SDI15 limits must be nonnegative and ordered.")
    if value <= warning_limit:
        return SDIStatus("green", "Sous le seuil de vigilance indicatif.")
    if value <= critical_limit:
        return SDIStatus("orange", "Vigilance : vérifier les exigences du fournisseur.")
    return SDIStatus("red", "Au-dessus du seuil critique indicatif.")


def simulate_evm(
    *,
    planned_value: float,
    earned_value: float,
    actual_cost: float,
    budget_at_completion: float,
    delay_days: int,
    overrun_cost: float,
    project_start: date,
    baseline_duration_days: int,
) -> EVMScenario:
    """Forecast EVM indices and PV/EV/AC curves under a delay/cost scenario."""
    for name, value in (
        ("planned_value", planned_value),
        ("earned_value", earned_value),
        ("actual_cost", actual_cost),
        ("budget_at_completion", budget_at_completion),
        ("overrun_cost", overrun_cost),
    ):
        _finite(name, value)
    if planned_value <= 0 or actual_cost <= 0 or budget_at_completion <= 0:
        raise ValueError("PV, AC, and BAC must be greater than zero.")
    if earned_value < 0 or earned_value > budget_at_completion:
        raise ValueError("EV must be between zero and BAC.")
    if planned_value > budget_at_completion:
        raise ValueError("PV cannot exceed BAC.")
    if overrun_cost < 0:
        raise ValueError("overrun_cost cannot be negative.")
    if isinstance(delay_days, bool) or not isinstance(delay_days, int) or delay_days < 0:
        raise ValueError("delay_days must be a nonnegative integer.")
    if (
        isinstance(baseline_duration_days, bool)
        or not isinstance(baseline_duration_days, int)
        or baseline_duration_days <= 0
    ):
        raise ValueError("baseline_duration_days must be a positive integer.")

    planned_rate = budget_at_completion / baseline_duration_days
    simulated_pv = min(
        budget_at_completion,
        planned_value + planned_rate * delay_days,
    )
    spi = earned_value / simulated_pv
    simulated_actual_cost = actual_cost + overrun_cost
    cpi = earned_value / simulated_actual_cost if earned_value else 0.0
    eac = budget_at_completion / cpi if cpi > 0 else None

    status_elapsed_days = round(
        baseline_duration_days * planned_value / budget_at_completion
    )
    status_date = project_start + timedelta(days=status_elapsed_days)
    remaining_work_days = (
        baseline_duration_days
        * (budget_at_completion - earned_value)
        / budget_at_completion
    )
    projected_finish = None
    if spi > 0:
        projected_finish = status_date + timedelta(
            days=delay_days + math.ceil(remaining_work_days / spi)
        )

    horizon_days = max(
        baseline_duration_days,
        (projected_finish - project_start).days if projected_finish else baseline_duration_days,
    )
    step_days = max(1, math.ceil(horizon_days / 30))
    sample_days = list(range(0, horizon_days + 1, step_days))
    if sample_days[-1] != horizon_days:
        sample_days.append(horizon_days)

    delay_end_day = status_elapsed_days + delay_days
    finish_day = (
        (projected_finish - project_start).days if projected_finish else None
    )
    forecast_eac = eac if eac is not None else simulated_actual_cost
    points: list[EVMPoint] = []
    for elapsed in sample_days:
        planned_fraction = min(1.0, elapsed / baseline_duration_days)
        planned = budget_at_completion * planned_fraction
        if finish_day is not None and elapsed >= finish_day:
            earned = budget_at_completion
            cost = forecast_eac
        elif elapsed <= status_elapsed_days:
            earned = (
                earned_value * elapsed / status_elapsed_days
                if status_elapsed_days
                else earned_value
            )
            cost = (
                actual_cost * elapsed / status_elapsed_days
                if status_elapsed_days
                else simulated_actual_cost
            )
        elif elapsed < delay_end_day or finish_day is None:
            earned = earned_value
            cost = simulated_actual_cost
        else:
            projection_span = max(1, finish_day - delay_end_day)
            progress = min(1.0, (elapsed - delay_end_day) / projection_span)
            earned = earned_value + (budget_at_completion - earned_value) * progress
            cost = simulated_actual_cost + (forecast_eac - simulated_actual_cost) * progress

        points.append(
            EVMPoint(
                day=project_start + timedelta(days=elapsed),
                planned_value=planned,
                earned_value=earned,
                actual_cost=cost,
            )
        )

    return EVMScenario(
        spi=spi,
        cpi=cpi,
        eac=eac,
        simulated_planned_value=simulated_pv,
        projected_finish=projected_finish,
        points=tuple(points),
    )
