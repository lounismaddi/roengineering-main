from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING


@dataclass(frozen=True, slots=True)
class ROCalculationInputs:
    permeate_flow_m3h: Decimal
    recovery_fraction: Decimal
    design_flux_lmh: Decimal
    element_area_m2: Decimal
    pump_pressure_rise_bar: Decimal
    pump_efficiency_fraction: Decimal
    motor_efficiency_fraction: Decimal
    vfd_efficiency_fraction: Decimal
    feed_tds_mg_l: Decimal | None = None
    permeate_tds_mg_l: Decimal | None = None
    minimum_temperature_c: Decimal | None = None
    design_temperature_c: Decimal | None = None
    maximum_temperature_c: Decimal | None = None
    feed_ph: Decimal | None = None
    sdi15: Decimal | None = None
    turbidity_ntu: Decimal | None = None
    elements_per_pressure_vessel: int | None = None
    calcium_mg_l: Decimal | None = None
    magnesium_mg_l: Decimal | None = None
    sodium_mg_l: Decimal | None = None
    potassium_mg_l: Decimal | None = None
    barium_mg_l: Decimal | None = None
    strontium_mg_l: Decimal | None = None
    chloride_mg_l: Decimal | None = None
    sulfate_mg_l: Decimal | None = None
    bicarbonate_mg_l: Decimal | None = None
    carbonate_mg_l: Decimal | None = None
    nitrate_mg_l: Decimal | None = None
    fluoride_mg_l: Decimal | None = None
    silica_mg_l: Decimal | None = None
    iron_mg_l: Decimal | None = None
    manganese_mg_l: Decimal | None = None
    boron_mg_l: Decimal | None = None
    toc_mg_l: Decimal | None = None
    free_chlorine_mg_l: Decimal | None = None
    alkalinity_mg_l_as_caco3: Decimal | None = None
    feed_source: str | None = None
    pretreatment_type: str | None = None


@dataclass(frozen=True, slots=True)
class ROCalculationResult:
    permeate_flow_m3h: Decimal
    recovery_fraction: Decimal
    recovery_percent: Decimal
    feed_flow_m3h: Decimal
    concentrate_flow_m3h: Decimal
    element_count: int
    total_membrane_area_m2: Decimal
    average_flux_lmh: Decimal
    pump_shaft_power_kw: Decimal
    pump_electrical_power_kw: Decimal
    specific_energy_kwh_m3: Decimal
    concentrate_tds_mg_l: Decimal | None
    feed_salt_mass_kg_h: Decimal | None
    permeate_salt_mass_kg_h: Decimal | None
    concentrate_salt_mass_kg_h: Decimal | None
    estimated_pressure_vessel_count: int | None
    feed_ideal_osmotic_pressure_bar: Decimal | None
    ionic_charge_balance_error_percent: Decimal | None


_ION_DATA: dict[str, tuple[Decimal, int]] = {
    "calcium_mg_l": (Decimal("40.078"), 2),
    "magnesium_mg_l": (Decimal("24.305"), 2),
    "sodium_mg_l": (Decimal("22.990"), 1),
    "potassium_mg_l": (Decimal("39.098"), 1),
    "barium_mg_l": (Decimal("137.327"), 2),
    "strontium_mg_l": (Decimal("87.62"), 2),
    "chloride_mg_l": (Decimal("35.45"), -1),
    "sulfate_mg_l": (Decimal("96.06"), -2),
    "bicarbonate_mg_l": (Decimal("61.0168"), -1),
    "carbonate_mg_l": (Decimal("60.0089"), -2),
    "nitrate_mg_l": (Decimal("62.0049"), -1),
    "fluoride_mg_l": (Decimal("18.998"), -1),
    "silica_mg_l": (Decimal("60.084"), 0),
}
_CHARGED_ION_FIELDS = tuple(
    field_name for field_name, (_, charge) in _ION_DATA.items() if charge
)
_ION_FIELD_NAMES = tuple(_ION_DATA)


def _require_decimal(name: str, value: Decimal) -> None:
    if not isinstance(value, Decimal):
        raise TypeError(f"{name} must be a Decimal.")
    if not value.is_finite():
        raise ValueError(f"{name} must be finite.")


def _require_positive(name: str, value: Decimal) -> None:
    _require_decimal(name, value)
    if value <= 0:
        raise ValueError(f"{name} must be greater than zero.")


def calculate_screening(inputs: ROCalculationInputs) -> ROCalculationResult:
    _require_positive("permeate_flow_m3h", inputs.permeate_flow_m3h)
    _require_positive("design_flux_lmh", inputs.design_flux_lmh)
    _require_positive("element_area_m2", inputs.element_area_m2)
    _require_positive("pump_pressure_rise_bar", inputs.pump_pressure_rise_bar)

    _require_decimal("recovery_fraction", inputs.recovery_fraction)
    if not Decimal("0") < inputs.recovery_fraction < Decimal("1"):
        raise ValueError("recovery_fraction must be strictly between zero and one.")

    for name, efficiency in (
        ("pump_efficiency_fraction", inputs.pump_efficiency_fraction),
        ("motor_efficiency_fraction", inputs.motor_efficiency_fraction),
        ("vfd_efficiency_fraction", inputs.vfd_efficiency_fraction),
    ):
        _require_decimal(name, efficiency)
        if not Decimal("0") < efficiency <= Decimal("1"):
            raise ValueError(f"{name} must be greater than zero and at most one.")

    has_feed_tds = inputs.feed_tds_mg_l is not None
    has_permeate_tds = inputs.permeate_tds_mg_l is not None
    if has_permeate_tds and not has_feed_tds:
        raise ValueError("feed_tds_mg_l is required when permeate TDS is supplied.")
    if has_feed_tds:
        feed_tds_mg_l = inputs.feed_tds_mg_l
        if feed_tds_mg_l is None:
            raise ValueError("feed_tds_mg_l is required.")
        _require_positive("feed_tds_mg_l", feed_tds_mg_l)
    if has_permeate_tds:
        permeate_tds_mg_l = inputs.permeate_tds_mg_l
        if permeate_tds_mg_l is None:
            raise ValueError("permeate_tds_mg_l is invalid.")
        _require_decimal("permeate_tds_mg_l", permeate_tds_mg_l)
        if permeate_tds_mg_l < 0:
            raise ValueError("permeate_tds_mg_l cannot be negative.")
        if inputs.feed_tds_mg_l is not None and permeate_tds_mg_l > inputs.feed_tds_mg_l:
            raise ValueError("permeate_tds_mg_l cannot exceed feed_tds_mg_l.")

    temperature_values = (
        inputs.minimum_temperature_c,
        inputs.design_temperature_c,
        inputs.maximum_temperature_c,
    )
    minimum_temperature_c, design_temperature_c, maximum_temperature_c = (
        temperature_values
    )
    if design_temperature_c is not None:
        _require_decimal("design_temperature_c", design_temperature_c)
        if design_temperature_c <= 0:
            raise ValueError("design_temperature_c must be positive.")
    if minimum_temperature_c is not None or maximum_temperature_c is not None:
        if (
            minimum_temperature_c is None
            or design_temperature_c is None
            or maximum_temperature_c is None
        ):
            raise ValueError("The complete operating temperature range is required.")
        for name, value in zip(
            (
                "minimum_temperature_c",
                "design_temperature_c",
                "maximum_temperature_c",
            ),
            temperature_values,
        ):
            if value is not None:
                _require_decimal(name, value)
        if (
            minimum_temperature_c <= 0
            or minimum_temperature_c > design_temperature_c
            or design_temperature_c > maximum_temperature_c
        ):
            raise ValueError("The operating temperatures must be positive and ordered.")

    for name, value, maximum in (
        ("feed_ph", inputs.feed_ph, Decimal("14")),
        ("sdi15", inputs.sdi15, Decimal("6.7")),
        ("turbidity_ntu", inputs.turbidity_ntu, None),
        ("iron_mg_l", inputs.iron_mg_l, None),
        ("manganese_mg_l", inputs.manganese_mg_l, None),
        ("boron_mg_l", inputs.boron_mg_l, None),
        ("toc_mg_l", inputs.toc_mg_l, None),
        ("free_chlorine_mg_l", inputs.free_chlorine_mg_l, None),
        ("alkalinity_mg_l_as_caco3", inputs.alkalinity_mg_l_as_caco3, None),
    ):
        if value is not None:
            _require_decimal(name, value)
            if value < 0 or (maximum is not None and value > maximum):
                raise ValueError(f"{name} is outside its valid range.")

    if inputs.elements_per_pressure_vessel is not None and (
        not isinstance(inputs.elements_per_pressure_vessel, int)
        or isinstance(inputs.elements_per_pressure_vessel, bool)
        or inputs.elements_per_pressure_vessel < 1
    ):
        raise ValueError("elements_per_pressure_vessel must be a positive integer.")

    ion_values = [getattr(inputs, field) for field in _ION_FIELD_NAMES]
    has_ion_analysis = any(value is not None for value in ion_values)
    ionic_charge_balance_error_percent = None
    feed_ideal_osmotic_pressure_bar = None
    if has_ion_analysis:
        if any(value is None for value in ion_values):
            raise ValueError("A complete ionic analysis is required.")
        if inputs.design_temperature_c is None:
            raise ValueError("design_temperature_c is required with an ionic analysis.")

        cation_meq_l = Decimal("0")
        anion_meq_l = Decimal("0")
        total_ions_mol_l = Decimal("0")
        for field_name, (molar_mass_g_mol, charge) in _ION_DATA.items():
            concentration_mg_l = getattr(inputs, field_name)
            if concentration_mg_l is None:
                raise ValueError("A complete ionic analysis is required.")
            _require_decimal(field_name, concentration_mg_l)
            if concentration_mg_l < 0:
                raise ValueError(f"{field_name} cannot be negative.")
            mol_l = concentration_mg_l / (molar_mass_g_mol * Decimal("1000"))
            total_ions_mol_l += mol_l
            if charge > 0:
                cation_meq_l += mol_l * Decimal("1000") * charge
            elif charge < 0:
                anion_meq_l += mol_l * Decimal("1000") * abs(charge)

        if cation_meq_l + anion_meq_l <= 0:
            raise ValueError("The ionic analysis must contain at least one charged ion.")
        ionic_charge_balance_error_percent = (
            abs(cation_meq_l - anion_meq_l)
            / ((cation_meq_l + anion_meq_l) / Decimal("2"))
            * Decimal("100")
        )
        gas_constant_l_bar_mol_k = Decimal("0.08314")
        temperature_k = inputs.design_temperature_c + Decimal("273.15")
        feed_ideal_osmotic_pressure_bar = (
            gas_constant_l_bar_mol_k * temperature_k * total_ions_mol_l
        )

    feed_flow_m3h = inputs.permeate_flow_m3h / inputs.recovery_fraction
    concentrate_flow_m3h = feed_flow_m3h - inputs.permeate_flow_m3h
    required_area_m2 = (
        inputs.permeate_flow_m3h * Decimal("1000") / inputs.design_flux_lmh
    )
    required_element_count = required_area_m2 / inputs.element_area_m2
    element_count = int(
        required_element_count.to_integral_value(rounding=ROUND_CEILING)
    )
    total_membrane_area_m2 = Decimal(element_count) * inputs.element_area_m2
    average_flux_lmh = (
        inputs.permeate_flow_m3h * Decimal("1000") / total_membrane_area_m2
    )
    estimated_pressure_vessel_count = None
    if inputs.elements_per_pressure_vessel is not None:
        estimated_pressure_vessel_count = (
            element_count + inputs.elements_per_pressure_vessel - 1
        ) // inputs.elements_per_pressure_vessel

    pump_shaft_power_kw = (
        feed_flow_m3h
        * inputs.pump_pressure_rise_bar
        / (Decimal("36") * inputs.pump_efficiency_fraction)
    )
    pump_electrical_power_kw = pump_shaft_power_kw / (
        inputs.motor_efficiency_fraction * inputs.vfd_efficiency_fraction
    )
    specific_energy_kwh_m3 = (
        pump_electrical_power_kw / inputs.permeate_flow_m3h
    )

    concentrate_tds_mg_l = None
    feed_salt_mass_kg_h = None
    permeate_salt_mass_kg_h = None
    concentrate_salt_mass_kg_h = None
    if (
        has_feed_tds
        and has_permeate_tds
        and inputs.feed_tds_mg_l is not None
    ):
        permeate_tds_mg_l = inputs.permeate_tds_mg_l
        if permeate_tds_mg_l is None:
            raise ValueError("Both feed and permeate TDS are required for a salt balance.")
        feed_salt_mass_kg_h = (
            feed_flow_m3h * inputs.feed_tds_mg_l / Decimal("1000")
        )
        permeate_salt_mass_kg_h = (
            inputs.permeate_flow_m3h * permeate_tds_mg_l / Decimal("1000")
        )
        concentrate_salt_mass_kg_h = (
            feed_salt_mass_kg_h - permeate_salt_mass_kg_h
        )
        concentrate_tds_mg_l = (
            concentrate_salt_mass_kg_h
            * Decimal("1000")
            / concentrate_flow_m3h
        )

    return ROCalculationResult(
        permeate_flow_m3h=inputs.permeate_flow_m3h,
        recovery_fraction=inputs.recovery_fraction,
        recovery_percent=inputs.recovery_fraction * Decimal("100"),
        feed_flow_m3h=feed_flow_m3h,
        concentrate_flow_m3h=concentrate_flow_m3h,
        element_count=element_count,
        total_membrane_area_m2=total_membrane_area_m2,
        average_flux_lmh=average_flux_lmh,
        pump_shaft_power_kw=pump_shaft_power_kw,
        pump_electrical_power_kw=pump_electrical_power_kw,
        specific_energy_kwh_m3=specific_energy_kwh_m3,
        concentrate_tds_mg_l=concentrate_tds_mg_l,
        feed_salt_mass_kg_h=feed_salt_mass_kg_h,
        permeate_salt_mass_kg_h=permeate_salt_mass_kg_h,
        concentrate_salt_mass_kg_h=concentrate_salt_mass_kg_h,
        estimated_pressure_vessel_count=estimated_pressure_vessel_count,
        feed_ideal_osmotic_pressure_bar=feed_ideal_osmotic_pressure_bar,
        ionic_charge_balance_error_percent=ionic_charge_balance_error_percent,
    )
