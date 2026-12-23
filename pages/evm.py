from dataclasses import dataclass
from decimal import Decimal
from typing import Literal


IndicatorStatus = Literal["red", "orange", "green"]


@dataclass(frozen=True, slots=True)
class EVMMetrics:
    planned_value: Decimal
    earned_value: Decimal
    actual_cost: Decimal
    schedule_variance: Decimal
    cost_variance: Decimal
    spi: Decimal
    cpi: Decimal
    warning_threshold: Decimal
    target_threshold: Decimal
    spi_status: IndicatorStatus
    cpi_status: IndicatorStatus


def _validate_finite(name: str, value: Decimal) -> None:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValueError(f"{name} must be a finite Decimal.")


def _indicator_status(
    index: Decimal,
    warning_threshold: Decimal,
    target_threshold: Decimal,
) -> IndicatorStatus:
    if index < warning_threshold:
        return "red"
    if index < target_threshold:
        return "orange"
    return "green"


def calculate_evm(
    *,
    planned_value: Decimal,
    earned_value: Decimal,
    actual_cost: Decimal,
    warning_threshold: Decimal,
    target_threshold: Decimal,
) -> EVMMetrics:
    for name, value in (
        ("planned_value", planned_value),
        ("earned_value", earned_value),
        ("actual_cost", actual_cost),
        ("warning_threshold", warning_threshold),
        ("target_threshold", target_threshold),
    ):
        _validate_finite(name, value)

    if planned_value <= 0 or actual_cost <= 0:
        raise ValueError("Planned value and actual cost must be greater than zero.")
    if earned_value < 0:
        raise ValueError("Earned value cannot be negative.")
    if warning_threshold <= 0 or target_threshold <= warning_threshold:
        raise ValueError("The target threshold must be greater than the warning threshold.")

    spi = earned_value / planned_value
    cpi = earned_value / actual_cost
    return EVMMetrics(
        planned_value=planned_value,
        earned_value=earned_value,
        actual_cost=actual_cost,
        schedule_variance=earned_value - planned_value,
        cost_variance=earned_value - actual_cost,
        spi=spi,
        cpi=cpi,
        warning_threshold=warning_threshold,
        target_threshold=target_threshold,
        spi_status=_indicator_status(spi, warning_threshold, target_threshold),
        cpi_status=_indicator_status(cpi, warning_threshold, target_threshold),
    )
