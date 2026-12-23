from decimal import Decimal

from django import forms

from .calculations import ROCalculationInputs


class CalculatorInputForm(forms.Form):
    permeate_flow_m3h = forms.DecimalField(
        label="Débit de perméat (m³/h)",
        max_digits=12,
        decimal_places=4,
        help_text="Débit de production visé.",
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    recovery_percent = forms.DecimalField(
        label="Conversion / récupération (%)",
        max_digits=7,
        decimal_places=4,
        help_text="Rapport débit perméat / débit d’alimentation; strictement entre 0 et 100 %.",
        widget=forms.NumberInput(attrs={"min": "0", "max": "100", "step": "any"}),
    )
    design_flux_lmh = forms.DecimalField(
        label="Flux moyen visé (LMH)",
        max_digits=12,
        decimal_places=4,
        help_text="À choisir selon la source et les limites du fabricant.",
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    element_area_m2 = forms.DecimalField(
        label="Surface active par élément (m²)",
        max_digits=12,
        decimal_places=4,
        help_text="Valeur de l’élément membranaire sélectionné.",
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    pump_pressure_rise_bar = forms.DecimalField(
        label="Différence de pression fournie par la pompe (bar)",
        max_digits=12,
        decimal_places=4,
        help_text="Différence de pression à travers la pompe, pas une pression de service isolée.",
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    pump_efficiency_percent = forms.DecimalField(
        label="Rendement de la pompe (%)",
        max_digits=7,
        decimal_places=4,
        help_text="Rendement hydraulique utilisé pour estimer la puissance à l’arbre.",
        widget=forms.NumberInput(attrs={"min": "0", "max": "100", "step": "any"}),
    )
    motor_efficiency_percent = forms.DecimalField(
        label="Rendement du moteur (%)",
        max_digits=7,
        decimal_places=4,
        help_text="Utilisé pour convertir la puissance à l’arbre en puissance électrique.",
        widget=forms.NumberInput(attrs={"min": "0", "max": "100", "step": "any"}),
    )
    vfd_efficiency_percent = forms.DecimalField(
        label="Rendement du variateur (%)",
        max_digits=7,
        decimal_places=4,
        help_text="Utilisé pour estimer la puissance électrique absorbée.",
        widget=forms.NumberInput(attrs={"min": "0", "max": "100", "step": "any"}),
    )
    feed_tds_mg_l = forms.DecimalField(
        label="TDS de l’eau d’alimentation (mg/L) — facultatif",
        required=False,
        max_digits=12,
        decimal_places=4,
        help_text="Renseignez aussi le TDS du perméat pour activer le bilan de sel simplifié.",
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    permeate_tds_mg_l = forms.DecimalField(
        label="TDS du perméat (mg/L) — facultatif",
        required=False,
        max_digits=12,
        decimal_places=4,
        help_text="À renseigner avec le TDS d’alimentation; utilisez une spécification ou une mesure.",
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    minimum_temperature_c = forms.DecimalField(
        label="Température minimale (°C)",
        required=False,
        max_digits=8,
        decimal_places=3,
        widget=forms.NumberInput(attrs={"step": "any"}),
    )
    design_temperature_c = forms.DecimalField(
        label="Température de calcul (°C)",
        required=False,
        max_digits=8,
        decimal_places=3,
        widget=forms.NumberInput(attrs={"step": "any"}),
    )
    maximum_temperature_c = forms.DecimalField(
        label="Température maximale (°C)",
        required=False,
        max_digits=8,
        decimal_places=3,
        widget=forms.NumberInput(attrs={"step": "any"}),
    )
    feed_ph = forms.DecimalField(
        label="pH de l’eau brute",
        required=False,
        max_digits=6,
        decimal_places=3,
        widget=forms.NumberInput(attrs={"min": "0", "max": "14", "step": "any"}),
    )
    sdi15 = forms.DecimalField(
        label="SDI15",
        required=False,
        max_digits=6,
        decimal_places=3,
        help_text="Indice mesuré sur 15 minutes; renseignez la valeur du laboratoire.",
        widget=forms.NumberInput(attrs={"min": "0", "max": "6.7", "step": "any"}),
    )
    turbidity_ntu = forms.DecimalField(
        label="Turbidité (NTU)",
        required=False,
        max_digits=8,
        decimal_places=3,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    elements_per_pressure_vessel = forms.IntegerField(
        label="Éléments par tube sous pression",
        required=False,
        min_value=1,
        help_text="Saisissez la configuration constructeur; le nombre de tubes est un arrondi arithmétique, pas une validation hydraulique.",
        widget=forms.NumberInput(attrs={"min": "1", "step": "1"}),
    )
    calcium_mg_l = forms.DecimalField(
        label="Calcium, Ca²⁺ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    magnesium_mg_l = forms.DecimalField(
        label="Magnésium, Mg²⁺ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    sodium_mg_l = forms.DecimalField(
        label="Sodium, Na⁺ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    potassium_mg_l = forms.DecimalField(
        label="Potassium, K⁺ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    barium_mg_l = forms.DecimalField(
        label="Baryum, Ba²⁺ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    strontium_mg_l = forms.DecimalField(
        label="Strontium, Sr²⁺ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    chloride_mg_l = forms.DecimalField(
        label="Chlorures, Cl⁻ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    sulfate_mg_l = forms.DecimalField(
        label="Sulfates, SO₄²⁻ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    bicarbonate_mg_l = forms.DecimalField(
        label="Bicarbonates, HCO₃⁻ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    carbonate_mg_l = forms.DecimalField(
        label="Carbonates, CO₃²⁻ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    nitrate_mg_l = forms.DecimalField(
        label="Nitrates, NO₃⁻ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    fluoride_mg_l = forms.DecimalField(
        label="Fluorures, F⁻ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    silica_mg_l = forms.DecimalField(
        label="Silice exprimée en SiO₂ (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    iron_mg_l = forms.DecimalField(
        label="Fer total (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    manganese_mg_l = forms.DecimalField(
        label="Manganèse total (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    boron_mg_l = forms.DecimalField(
        label="Bore (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    toc_mg_l = forms.DecimalField(
        label="Carbone organique total, COT (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    free_chlorine_mg_l = forms.DecimalField(
        label="Chlore libre résiduel (mg/L)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    alkalinity_mg_l_as_caco3 = forms.DecimalField(
        label="Alcalinité (mg/L en CaCO₃)", required=False, max_digits=12, decimal_places=4,
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    feed_source = forms.ChoiceField(
        label="Origine de l’eau",
        required=False,
        choices=(
            ("", "Non précisée"),
            ("well", "Eau souterraine / forage"),
            ("surface", "Eau de surface"),
            ("seawater", "Eau de mer"),
            ("reuse", "Eau usée traitée / réutilisation"),
            ("other", "Autre"),
        ),
    )
    pretreatment_type = forms.ChoiceField(
        label="Prétraitement connu",
        required=False,
        help_text="Information de contexte uniquement; aucune validation de performance n’est effectuée.",
        choices=(
            ("", "Non précisé"),
            ("media", "Filtration sur média"),
            ("cartridge", "Filtration cartouche"),
            ("uf_mf", "Microfiltration / ultrafiltration"),
            ("other", "Autre / à préciser"),
        ),
    )

    positive_fields = (
        "permeate_flow_m3h",
        "design_flux_lmh",
        "element_area_m2",
        "pump_pressure_rise_bar",
        "pump_efficiency_percent",
        "motor_efficiency_percent",
        "vfd_efficiency_percent",
    )
    efficiency_fields = (
        "pump_efficiency_percent",
        "motor_efficiency_percent",
        "vfd_efficiency_percent",
    )
    temperature_fields = (
        "minimum_temperature_c",
        "design_temperature_c",
        "maximum_temperature_c",
    )
    ion_analysis_fields = (
        "calcium_mg_l",
        "magnesium_mg_l",
        "sodium_mg_l",
        "potassium_mg_l",
        "barium_mg_l",
        "strontium_mg_l",
        "chloride_mg_l",
        "sulfate_mg_l",
        "bicarbonate_mg_l",
        "carbonate_mg_l",
        "nitrate_mg_l",
        "fluoride_mg_l",
        "silica_mg_l",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            field.widget.attrs["inputmode"] = "decimal"
            field.widget.attrs["aria-describedby"] = (
                f"id_{name}_help id_{name}_errors"
            )

    def clean(self):
        cleaned_data = super().clean()

        for name in self.positive_fields:
            value = cleaned_data.get(name)
            if value is not None and (not value.is_finite() or value <= 0):
                self.add_error(name, "Saisissez une valeur strictement positive.")

        recovery_percent = cleaned_data.get("recovery_percent")
        if recovery_percent is not None and (
            not recovery_percent.is_finite()
            or not Decimal("0") < recovery_percent < Decimal("100")
        ):
            self.add_error(
                "recovery_percent",
                "La conversion doit être strictement comprise entre 0 et 100 %.",
            )

        for name in self.efficiency_fields:
            value = cleaned_data.get(name)
            if value is not None and (
                not value.is_finite() or value > Decimal("100")
            ):
                self.add_error(name, "Le rendement doit être supérieur à 0 et au plus égal à 100 %.")

        temperature_values = [cleaned_data.get(name) for name in self.temperature_fields]
        minimum_temperature_c, design_temperature_c, maximum_temperature_c = (
            temperature_values
        )
        if (
            minimum_temperature_c is not None
            or maximum_temperature_c is not None
        ):
            if (
                minimum_temperature_c is None
                or design_temperature_c is None
                or maximum_temperature_c is None
            ):
                message = (
                    "Pour une plage de température, renseignez les valeurs "
                    "minimale, de calcul et maximale."
                )
                for name, value in zip(self.temperature_fields, temperature_values):
                    if value is None:
                        self.add_error(name, message)
            elif not (
                Decimal("0")
                < minimum_temperature_c
                <= design_temperature_c
                <= maximum_temperature_c
            ):
                self.add_error(
                    "design_temperature_c",
                    "Les températures doivent être positives et ordonnées : minimale ≤ calcul ≤ maximale.",
                )
        elif design_temperature_c is not None and design_temperature_c <= 0:
            self.add_error(
                "design_temperature_c",
                "La température de calcul doit être positive.",
            )

        for name, maximum, message in (
            ("feed_ph", Decimal("14"), "Le pH doit être compris entre 0 et 14."),
            ("sdi15", Decimal("6.7"), "Le SDI15 doit être compris entre 0 et 6,7."),
            ("turbidity_ntu", None, "La turbidité ne peut pas être négative."),
        ):
            value = cleaned_data.get(name)
            if value is not None and (
                value < 0 or (maximum is not None and value > maximum)
            ):
                self.add_error(name, message)

        ion_values = [cleaned_data.get(name) for name in self.ion_analysis_fields]
        if any(value is not None for value in ion_values):
            for name, value in zip(self.ion_analysis_fields, ion_values):
                if value is None:
                    self.add_error(
                        name,
                        "Pour calculer l’équilibre ionique, renseignez l’analyse complète ou effacez tous les ions.",
                    )
                elif value < 0:
                    self.add_error(name, "La concentration ne peut pas être négative.")
            if cleaned_data.get("design_temperature_c") is None:
                self.add_error(
                    "design_temperature_c",
                    "La température de calcul est requise avec l’analyse ionique.",
                )
            elif sum(value or Decimal("0") for value in ion_values) == 0:
                self.add_error(
                    "calcium_mg_l",
                    "L’analyse ionique doit contenir au moins une concentration positive.",
                )

        feed_tds_mg_l = cleaned_data.get("feed_tds_mg_l")
        permeate_tds_mg_l = cleaned_data.get("permeate_tds_mg_l")
        if feed_tds_mg_l is None and permeate_tds_mg_l is not None:
            message = "Le TDS d’alimentation est requis si le TDS du perméat est fourni."
            self.add_error("permeate_tds_mg_l", message)
        if feed_tds_mg_l is not None and (
            not feed_tds_mg_l.is_finite() or feed_tds_mg_l <= 0
        ):
            self.add_error("feed_tds_mg_l", "Le TDS d’alimentation doit être positif.")
        if permeate_tds_mg_l is not None:
            if not permeate_tds_mg_l.is_finite() or permeate_tds_mg_l < 0:
                self.add_error("permeate_tds_mg_l", "Le TDS du perméat ne peut pas être négatif.")
            elif feed_tds_mg_l is not None and permeate_tds_mg_l > feed_tds_mg_l:
                self.add_error(
                    "permeate_tds_mg_l",
                    "Pour ce bilan simplifié, le TDS du perméat ne doit pas dépasser celui de l’alimentation.",
                )

        for name, field in self.fields.items():
            if self._errors.get(name):
                field.widget.attrs["aria-invalid"] = "true"
            else:
                field.widget.attrs.pop("aria-invalid", None)

        return cleaned_data

    def to_calculation_inputs(self) -> ROCalculationInputs:
        if not self.is_valid():
            raise ValueError("Les données du formulaire doivent être valides.")

        data = self.cleaned_data
        return ROCalculationInputs(
            permeate_flow_m3h=data["permeate_flow_m3h"],
            recovery_fraction=data["recovery_percent"] / Decimal("100"),
            design_flux_lmh=data["design_flux_lmh"],
            element_area_m2=data["element_area_m2"],
            pump_pressure_rise_bar=data["pump_pressure_rise_bar"],
            pump_efficiency_fraction=(
                data["pump_efficiency_percent"] / Decimal("100")
            ),
            motor_efficiency_fraction=(
                data["motor_efficiency_percent"] / Decimal("100")
            ),
            vfd_efficiency_fraction=(
                data["vfd_efficiency_percent"] / Decimal("100")
            ),
            feed_tds_mg_l=data.get("feed_tds_mg_l"),
            permeate_tds_mg_l=data.get("permeate_tds_mg_l"),
            minimum_temperature_c=data.get("minimum_temperature_c"),
            design_temperature_c=data.get("design_temperature_c"),
            maximum_temperature_c=data.get("maximum_temperature_c"),
            feed_ph=data.get("feed_ph"),
            sdi15=data.get("sdi15"),
            turbidity_ntu=data.get("turbidity_ntu"),
            elements_per_pressure_vessel=data.get(
                "elements_per_pressure_vessel"
            ),
            **{
                field_name: data.get(field_name)
                for field_name in self.ion_analysis_fields
            },
            iron_mg_l=data.get("iron_mg_l"),
            manganese_mg_l=data.get("manganese_mg_l"),
            boron_mg_l=data.get("boron_mg_l"),
            toc_mg_l=data.get("toc_mg_l"),
            free_chlorine_mg_l=data.get("free_chlorine_mg_l"),
            alkalinity_mg_l_as_caco3=data.get("alkalinity_mg_l_as_caco3"),
            feed_source=data.get("feed_source") or None,
            pretreatment_type=data.get("pretreatment_type") or None,
        )
