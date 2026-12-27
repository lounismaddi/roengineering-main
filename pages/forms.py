from decimal import Decimal

from django import forms
from django.core.validators import MinValueValidator

from modules.currency import COST_CURRENCY, EUR_TO_DZD_REFERENCE_RATE


class ContactRequestForm(forms.Form):
    name = forms.CharField(
        label="Nom",
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    email = forms.EmailField(
        label="Adresse e-mail",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    phone = forms.CharField(
        label="Téléphone (facultatif)",
        required=False,
        max_length=40,
        widget=forms.TelInput(attrs={"autocomplete": "tel"}),
    )
    project_type = forms.CharField(
        label="Type de projet",
        max_length=120,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )
    permeate_flow_m3h = forms.DecimalField(
        label="Débit souhaité (m³/h) — facultatif",
        required=False,
        max_digits=12,
        decimal_places=4,
        validators=[MinValueValidator(0.0001)],
        widget=forms.NumberInput(attrs={"min": "0.0001", "step": "any"}),
    )
    message = forms.CharField(
        label="Message",
        max_length=5000,
        widget=forms.Textarea(attrs={"rows": 6}),
    )
    website = forms.CharField(
        label="Ne pas remplir ce champ",
        required=False,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "off",
                "tabindex": "-1",
                "aria-hidden": "true",
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            if name != "website":
                field.widget.attrs["aria-describedby"] = f"id_{name}_errors"

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("website"):
            self.add_error(None, "La demande n’a pas pu être traitée.")
        for name, field in self.fields.items():
            if self._errors.get(name):
                field.widget.attrs["aria-invalid"] = "true"
            else:
                field.widget.attrs.pop("aria-invalid", None)
        return cleaned_data


class EVMInputForm(forms.Form):
    planned_value = forms.DecimalField(
        label="Valeur planifiée (PV) · DZD",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
        help_text="Valeur budgétée du travail planifié à la date d’analyse.",
        widget=forms.NumberInput(attrs={"min": "0.01", "step": "any"}),
    )
    earned_value = forms.DecimalField(
        label="Valeur acquise (EV) · DZD",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0"),
        help_text="Valeur budgétée du travail réellement réalisé.",
        widget=forms.NumberInput(attrs={"min": "0", "step": "any"}),
    )
    actual_cost = forms.DecimalField(
        label="Coût réel (AC) · DZD",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
        help_text="Dépense réelle cumulée à la même date d’analyse.",
        widget=forms.NumberInput(attrs={"min": "0.01", "step": "any"}),
    )
    cost_unit = forms.CharField(
        label="Devise des montants",
        initial=COST_CURRENCY,
        max_length=3,
        disabled=True,
        help_text=(
            f"Saisissez tous les montants en {COST_CURRENCY}. "
            f"Taux de référence indicatif : 1 EUR ≈ {EUR_TO_DZD_REFERENCE_RATE} DZD."
        ),
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )
    warning_threshold = forms.DecimalField(
        label="Seuil d’alerte orange",
        max_digits=8,
        decimal_places=4,
        min_value=Decimal("0.0001"),
        help_text="Indice inférieur à ce seuil : rouge. À définir selon le projet.",
        widget=forms.NumberInput(attrs={"min": "0.0001", "step": "any"}),
    )
    target_threshold = forms.DecimalField(
        label="Seuil cible vert",
        max_digits=8,
        decimal_places=4,
        min_value=Decimal("0.0001"),
        help_text="Indice égal ou supérieur : vert; entre les seuils : orange.",
        widget=forms.NumberInput(attrs={"min": "0.0001", "step": "any"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            field.widget.attrs["aria-describedby"] = f"id_{name}_help id_{name}_errors"

    def clean(self):
        cleaned_data = super().clean()
        warning_threshold = cleaned_data.get("warning_threshold")
        target_threshold = cleaned_data.get("target_threshold")
        if (
            warning_threshold is not None
            and target_threshold is not None
            and warning_threshold >= target_threshold
        ):
            self.add_error(
                "target_threshold",
                "Le seuil cible vert doit être supérieur au seuil d’alerte orange.",
            )

        for name, field in self.fields.items():
            if self._errors.get(name):
                field.widget.attrs["aria-invalid"] = "true"
            else:
                field.widget.attrs.pop("aria-invalid", None)
        return cleaned_data
