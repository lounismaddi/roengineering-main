"""Indicative pipe sizing and pressure-loss calculations in SI units."""

from dataclasses import dataclass
import math


DN_CANDIDATES_MM = (
    15, 20, 25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300, 350,
    400, 450, 500, 600, 700, 800, 900, 1000, 1200,
)
PN_CANDIDATES_BAR = (6, 10, 16, 25, 40)
GRAVITY_M_S2 = 9.80665


@dataclass(frozen=True)
class HydraulicResult:
    velocity_m_s: float
    reynolds_number: float
    darcy_friction_factor: float
    linear_loss_m: float
    minor_loss_m: float
    total_loss_m: float
    total_loss_bar: float
    hazen_williams_loss_m: float
    recommended_dn_mm: int
    recommended_pn_bar: int | None
    velocity_within_limit: bool
    pressure_within_range: bool


def _finite(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number.")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")


def calculate_pipe_losses(
    *,
    flow_m3_h: float,
    length_m: float,
    internal_diameter_m: float,
    roughness_m: float,
    minor_loss_coefficient: float,
    hazen_williams_c: float,
    design_pressure_bar: float,
    max_velocity_m_s: float,
    kinematic_viscosity_m2_s: float = 1.004e-6,
    density_kg_m3: float = 998.2,
) -> HydraulicResult:
    """Calculate Darcy-Weisbach, Hazen-Williams, and DN/PN screening values."""
    values = (
        ("flow_m3_h", flow_m3_h),
        ("length_m", length_m),
        ("internal_diameter_m", internal_diameter_m),
        ("roughness_m", roughness_m),
        ("minor_loss_coefficient", minor_loss_coefficient),
        ("hazen_williams_c", hazen_williams_c),
        ("design_pressure_bar", design_pressure_bar),
        ("max_velocity_m_s", max_velocity_m_s),
        ("kinematic_viscosity_m2_s", kinematic_viscosity_m2_s),
        ("density_kg_m3", density_kg_m3),
    )
    for name, value in values:
        _finite(name, value)
    for name, value in (
        ("flow_m3_h", flow_m3_h),
        ("internal_diameter_m", internal_diameter_m),
        ("hazen_williams_c", hazen_williams_c),
        ("max_velocity_m_s", max_velocity_m_s),
        ("kinematic_viscosity_m2_s", kinematic_viscosity_m2_s),
        ("density_kg_m3", density_kg_m3),
    ):
        if value <= 0:
            raise ValueError(f"{name} must be greater than zero.")
    if min(length_m, roughness_m, minor_loss_coefficient, design_pressure_bar) < 0:
        raise ValueError("Length, roughness, loss coefficient, and pressure cannot be negative.")

    flow_m3_s = flow_m3_h / 3600
    area_m2 = math.pi * internal_diameter_m**2 / 4
    velocity = flow_m3_s / area_m2
    reynolds = velocity * internal_diameter_m / kinematic_viscosity_m2_s
    if reynolds <= 2300:
        friction_factor = 64 / reynolds
    else:
        relative_roughness = roughness_m / internal_diameter_m
        friction_factor = 0.25 / math.log10(
            relative_roughness / 3.7 + 5.74 / reynolds**0.9
        ) ** 2

    linear_loss = friction_factor * length_m / internal_diameter_m * (
        velocity**2 / (2 * GRAVITY_M_S2)
    )
    minor_loss = minor_loss_coefficient * velocity**2 / (2 * GRAVITY_M_S2)
    total_loss = linear_loss + minor_loss
    total_loss_bar = total_loss * density_kg_m3 * GRAVITY_M_S2 / 100000
    hazen_loss = (
        10.67
        * length_m
        * flow_m3_s**1.852
        / (hazen_williams_c**1.852 * internal_diameter_m**4.8704)
    )

    recommended_dn = next(
        (
            dn
            for dn in DN_CANDIDATES_MM
            if flow_m3_s / (math.pi * (dn / 1000) ** 2 / 4) <= max_velocity_m_s
        ),
        DN_CANDIDATES_MM[-1],
    )
    recommended_pn = next(
        (pn for pn in PN_CANDIDATES_BAR if pn >= design_pressure_bar),
        None,
    )
    recommended_velocity = flow_m3_s / (
        math.pi * (recommended_dn / 1000) ** 2 / 4
    )

    return HydraulicResult(
        velocity_m_s=velocity,
        reynolds_number=reynolds,
        darcy_friction_factor=friction_factor,
        linear_loss_m=linear_loss,
        minor_loss_m=minor_loss,
        total_loss_m=total_loss,
        total_loss_bar=total_loss_bar,
        hazen_williams_loss_m=hazen_loss,
        recommended_dn_mm=recommended_dn,
        recommended_pn_bar=recommended_pn,
        velocity_within_limit=recommended_velocity <= max_velocity_m_s,
        pressure_within_range=recommended_pn is not None,
    )
