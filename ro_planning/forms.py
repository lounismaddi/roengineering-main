from decimal import Decimal

from django import forms


class PlanningRequestForm(forms.Form):
    calculation_context_token = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
    )
    project_name = forms.CharField(
        label="Nom du projet",
        max_length=100,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )
    start_date = forms.DateField(
        label="Date de début souhaitée",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    working_days_per_week = forms.ChoiceField(
        label="Calendrier de travail",
        choices=(
            ("5", "5 jours par semaine · 8 h par jour"),
            ("6", "6 jours par semaine · 8 h par jour"),
        ),
        initial="5",
    )
    permeate_flow_m3h = forms.DecimalField(
        label="Débit de perméat visé en m³/h — facultatif",
        required=False,
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
        widget=forms.NumberInput(attrs={"min": "0.01", "step": "any"}),
    )
    project_context = forms.CharField(
        label="Contexte et contraintes du projet",
        max_length=2000,
        help_text=(
            "Ne saisissez pas de données confidentielles. Ces informations "
            "seront transmises à Gemini pour l’analyse ou le brouillon."
        ),
        widget=forms.Textarea(attrs={"rows": 5}),
    )

    def __init__(self, *args, require_schedule: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        if not require_schedule:
            self.fields["start_date"].required = False
            self.fields["working_days_per_week"].required = False
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            description_ids = [f"id_{name}_errors"]
            if field.help_text:
                description_ids.insert(0, f"id_{name}_help")
            field.widget.attrs["aria-describedby"] = " ".join(description_ids)
        self.fields["working_days_per_week"].widget.attrs["class"] = "form-control"

    def clean_project_name(self):
        project_name = self.cleaned_data["project_name"].strip()
        if any(character in project_name for character in "\t\r\n"):
            raise forms.ValidationError(
                "Le nom du projet ne peut pas contenir de tabulation ou de saut de ligne."
            )
        try:
            project_name.encode("cp1252")
        except UnicodeEncodeError as exc:
            raise forms.ValidationError(
                "Utilisez des caractères compatibles avec l’encodage P6 Windows-1252."
            ) from exc
        return project_name

    def clean_project_context(self):
        project_context = self.cleaned_data["project_context"].strip()
        if not project_context:
            raise forms.ValidationError("Décrivez brièvement le projet.")
        return project_context

    def clean(self):
        cleaned_data = super().clean()
        for name, field in self.fields.items():
            if self._errors.get(name):
                field.widget.attrs["aria-invalid"] = "true"
            else:
                field.widget.attrs.pop("aria-invalid", None)
        return cleaned_data
