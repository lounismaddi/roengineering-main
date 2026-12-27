"""Screening calculations for water chemistry, pretreatment, and RO energy costs in DZD."""

from dataclasses import dataclass
import math
from typing import Mapping


Status = str

ION_DATA: dict[str, tuple[str, float, int]] = {
    "calcium": ("Ca²⁺", 40.078, 2),
    "magnesium": ("Mg²⁺", 24.305, 2),
    "sodium": ("Na⁺", 22.990, 1),
    "potassium": ("K⁺", 39.098, 1),
    "barium": ("Ba²⁺", 137.327, 2),
    "strontium": ("Sr²⁺", 87.620, 2),
    "chloride": ("Cl⁻", 35.450, -1),
    "sulfate": ("SO₄²⁻", 96.060, -2),
    "bicarbonate": ("HCO₃⁻", 61.017, -1),
    "carbonate": ("CO₃²⁻", 60.009, -2),
    "nitrate": ("NO₃⁻", 62.005, -1),
    "fluoride": ("F⁻", 18.998, -1),
}


@dataclass(frozen=True)
class IonBalanceResult:
    cations_meq_l: float
    anions_meq_l: float
    error_percent: float
    status: Status
    species_meq_l: dict[str, float]


@dataclass(frozen=True)
class ScalingIndices:
    saturation_ph: float
    lsi: float
    rsi: float
    lsi_status: Status
    rsi_status: Status
    lsi_diagnosis: str
    rsi_diagnosis: str


@dataclass(frozen=True)
class PretreatmentResult:
    reagent_doses_kg_h: dict[str, float]
    contact_time_min: float
    velocity_gradient_s: float
    turbidity_removal_percent: float | None


@dataclass(frozen=True)
class EnergyScenario:
    name: str
    specific_energy_kwh_m3: float
    energy_cost_dzd_per_m3: float


@dataclass(frozen=True)
class EnergyComparison:
    without_erd: EnergyScenario
    with_erd: EnergyScenario
    energy_saving_percent: float


def _finite(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number.")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")


def _positive(name: str, value: float) -> None:
    _finite(name, value)
    if value <= 0:
        raise ValueError(f"{name} must be greater than zero.")


def calculate_ion_balance(ions_mg_l: Mapping[str, float]) -> IonBalanceResult:
    """Convert a complete ion analysis from mg/L to meq/L and check charge."""
    missing = set(ION_DATA) - set(ions_mg_l)
    unknown = set(ions_mg_l) - set(ION_DATA)
    if missing or unknown:
        raise ValueError(
            f"Provide exactly the supported ion fields; missing={sorted(missing)}, "
            f"unknown={sorted(unknown)}."
        )

    species_meq_l: dict[str, float] = {}
    cations = 0.0
    anions = 0.0
    for key, concentration in ions_mg_l.items():
        _finite(f"{key}_mg_l", concentration)
        if concentration < 0:
            raise ValueError(f"{key}_mg_l cannot be negative.")
        _label, molar_mass, charge = ION_DATA[key]
        equivalent_concentration = concentration * abs(charge) / molar_mass
        species_meq_l[key] = equivalent_concentration
        if charge > 0:
            cations += equivalent_concentration
        else:
            anions += equivalent_concentration

    average_charge = (cations + anions) / 2
    if average_charge <= 0:
        raise ValueError("At least one cation and one anion concentration are required.")

    error_percent = abs(cations - anions) / average_charge * 100
    status = "green" if error_percent <= 5 else "orange" if error_percent <= 10 else "red"
    return IonBalanceResult(
        cations_meq_l=cations,
        anions_meq_l=anions,
        error_percent=error_percent,
        status=status,
        species_meq_l=species_meq_l,
    )


def calculate_scaling_indices(
    *,
    ph: float,
    temperature_c: float,
    tds_mg_l: float,
    calcium_hardness_mg_l_as_caco3: float,
    alkalinity_mg_l_as_caco3: float,
) -> ScalingIndices:
    """Calculate screening LSI/RSI using the conventional empirical pHs equation."""
    for name, value in (
        ("ph", ph),
        ("temperature_c", temperature_c),
        ("tds_mg_l", tds_mg_l),
        ("calcium_hardness_mg_l_as_caco3", calcium_hardness_mg_l_as_caco3),
        ("alkalinity_mg_l_as_caco3", alkalinity_mg_l_as_caco3),
    ):
        _finite(name, value)
    if not 0 <= ph <= 14:
        raise ValueError("ph must be between 0 and 14.")
    if temperature_c <= -273.15:
        raise ValueError("temperature_c must be above absolute zero.")
    for name, value in (
        ("tds_mg_l", tds_mg_l),
        ("calcium_hardness_mg_l_as_caco3", calcium_hardness_mg_l_as_caco3),
        ("alkalinity_mg_l_as_caco3", alkalinity_mg_l_as_caco3),
    ):
        _positive(name, value)

    a = (math.log10(tds_mg_l) - 1) / 10
    b = -13.12 * math.log10(temperature_c + 273.15) + 34.55
    c = math.log10(calcium_hardness_mg_l_as_caco3) - 0.4
    d = math.log10(alkalinity_mg_l_as_caco3)
    saturation_ph = (9.3 + a + b) - (c + d)
    lsi = ph - saturation_ph
    rsi = 2 * saturation_ph - ph

    if lsi < -0.5:
        lsi_status, lsi_diagnosis = "red", "Sous-saturation marquée : corrosion à investiguer."
    elif lsi < 0:
        lsi_status, lsi_diagnosis = "orange", "Tendance corrosive à surveiller."
    elif lsi <= 0.5:
        lsi_status, lsi_diagnosis = "green", "Équilibre ou faible tendance à l’entartrage."
    else:
        lsi_status, lsi_diagnosis = "red", "Sursaturation : risque d’entartrage à vérifier."

    if rsi < 5.5:
        rsi_status, rsi_diagnosis = "red", "Risque d’entartrage élevé selon le criblage RSI."
    elif rsi < 6.5:
        rsi_status, rsi_diagnosis = "orange", "Tendance à l’entartrage à surveiller."
    elif rsi <= 7:
        rsi_status, rsi_diagnosis = "green", "Équilibre indicatif selon le criblage RSI."
    else:
        rsi_status, rsi_diagnosis = "red", "Tendance corrosive à confirmer."

    return ScalingIndices(
        saturation_ph=saturation_ph,
        lsi=lsi,
        rsi=rsi,
        lsi_status=lsi_status,
        rsi_status=rsi_status,
        lsi_diagnosis=lsi_diagnosis,
        rsi_diagnosis=rsi_diagnosis,
    )


def calculate_pretreatment(
    *,
    flow_m3_h: float,
    doses_mg_l: Mapping[str, float],
    tank_volume_m3: float,
    power_w: float,
    dynamic_viscosity_pa_s: float,
    raw_turbidity_ntu: float | None = None,
    treated_turbidity_ntu: float | None = None,
) -> PretreatmentResult:
    """Convert chemical doses and tank/mixer inputs; jar results are measured inputs."""
    _positive("flow_m3_h", flow_m3_h)
    _positive("tank_volume_m3", tank_volume_m3)
    _finite("power_w", power_w)
    if power_w < 0:
        raise ValueError("power_w cannot be negative.")
    _positive("dynamic_viscosity_pa_s", dynamic_viscosity_pa_s)
    if not doses_mg_l:
        raise ValueError("At least one reagent dose is required.")

    reagent_doses_kg_h: dict[str, float] = {}
    for reagent, dose in doses_mg_l.items():
        _finite(f"{reagent}_mg_l", dose)
        if dose < 0:
            raise ValueError(f"{reagent}_mg_l cannot be negative.")
        reagent_doses_kg_h[reagent] = dose * flow_m3_h / 1000

    has_raw = raw_turbidity_ntu is not None
    has_treated = treated_turbidity_ntu is not None
    if has_raw != has_treated:
        raise ValueError("Provide both raw and treated turbidity, or neither.")
    turbidity_removal_percent = None
    if has_raw and has_treated:
        _finite("raw_turbidity_ntu", raw_turbidity_ntu)
        _finite("treated_turbidity_ntu", treated_turbidity_ntu)
        if raw_turbidity_ntu <= 0 or treated_turbidity_ntu < 0:
            raise ValueError("Raw turbidity must be positive and treated turbidity nonnegative.")
        if treated_turbidity_ntu > raw_turbidity_ntu:
            raise ValueError("Treated turbidity cannot exceed raw turbidity.")
        turbidity_removal_percent = (
            (raw_turbidity_ntu - treated_turbidity_ntu) / raw_turbidity_ntu * 100
        )

    gradient = math.sqrt(power_w / (dynamic_viscosity_pa_s * tank_volume_m3))
    return PretreatmentResult(
        reagent_doses_kg_h=reagent_doses_kg_h,
        contact_time_min=tank_volume_m3 / flow_m3_h * 60,
        velocity_gradient_s=gradient,
        turbidity_removal_percent=turbidity_removal_percent,
    )


def compare_energy_scenarios(
    *,
    permeate_flow_m3_h: float,
    recovery_fraction: float,
    pump_pressure_bar: float,
    pump_efficiency: float,
    motor_efficiency: float,
    vfd_efficiency: float,
    electricity_tariff_dzd_per_kwh: float,
    erd_efficiency: float,
    booster_pressure_bar: float = 0,
) -> EnergyComparison:
    """Estimate HP pumping energy with no ERD and with hydraulic ERD recovery."""
    _positive("permeate_flow_m3_h", permeate_flow_m3_h)
    _positive("pump_pressure_bar", pump_pressure_bar)
    if not 0 < recovery_fraction < 1:
        raise ValueError("recovery_fraction must be strictly between zero and one.")
    for name, efficiency in (
        ("pump_efficiency", pump_efficiency),
        ("motor_efficiency", motor_efficiency),
        ("vfd_efficiency", vfd_efficiency),
        ("erd_efficiency", erd_efficiency),
    ):
        _finite(name, efficiency)
        if not 0 < efficiency <= 1:
            raise ValueError(f"{name} must be greater than zero and at most one.")
    _finite("electricity_tariff_dzd_per_kwh", electricity_tariff_dzd_per_kwh)
    if electricity_tariff_dzd_per_kwh < 0:
        raise ValueError("electricity_tariff_dzd_per_kwh cannot be negative.")
    _finite("booster_pressure_bar", booster_pressure_bar)
    if booster_pressure_bar < 0:
        raise ValueError("booster_pressure_bar cannot be negative.")

    feed_flow_m3_h = permeate_flow_m3_h / recovery_fraction
    concentrate_flow_m3_h = feed_flow_m3_h - permeate_flow_m3_h
    electrical_efficiency = pump_efficiency * motor_efficiency * vfd_efficiency
    gross_hydraulic_kw = feed_flow_m3_h * pump_pressure_bar / 36
    booster_hydraulic_kw = feed_flow_m3_h * booster_pressure_bar / 36
    recovered_hydraulic_kw = (
        concentrate_flow_m3_h * pump_pressure_bar * erd_efficiency / 36
    )

    def scenario(name: str, recovered_kw: float) -> EnergyScenario:
        net_hydraulic_kw = max(0.0, gross_hydraulic_kw - recovered_kw)
        electrical_kw = (net_hydraulic_kw + booster_hydraulic_kw) / electrical_efficiency
        specific_energy = electrical_kw / permeate_flow_m3_h
        return EnergyScenario(
            name=name,
            specific_energy_kwh_m3=specific_energy,
            energy_cost_dzd_per_m3=specific_energy * electricity_tariff_dzd_per_kwh,
        )

    without_erd = scenario("Sans récupérateur d’énergie", 0)
    with_erd = scenario("Avec récupérateur d’énergie (PX)", recovered_hydraulic_kw)
    saving = (
        (without_erd.specific_energy_kwh_m3 - with_erd.specific_energy_kwh_m3)
        / without_erd.specific_energy_kwh_m3
        * 100
    )
    return EnergyComparison(without_erd, with_erd, saving)
