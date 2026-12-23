from dataclasses import fields
from decimal import Decimal, InvalidOperation
from io import BytesIO
import secrets
from typing import Any
from xml.sax.saxutils import escape

from django.core import signing
from django.urls import reverse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .calculations import ROCalculationInputs, ROCalculationResult

REPORT_TOKEN_SALT = "ro_calculator.pdf_report"
REPORT_TOKEN_MAX_AGE_SECONDS = 24 * 60 * 60
_REQUIRED_INPUTS = {
    "permeate_flow_m3h",
    "recovery_fraction",
    "design_flux_lmh",
    "element_area_m2",
    "pump_pressure_rise_bar",
    "pump_efficiency_fraction",
    "motor_efficiency_fraction",
    "vfd_efficiency_fraction",
}
_OPTIONAL_INTEGER_INPUTS = {"elements_per_pressure_vessel"}
_OPTIONAL_TEXT_INPUTS = {"feed_source", "pretreatment_type"}
_OPTIONAL_DECIMAL_INPUTS = {
    field.name for field in fields(ROCalculationInputs)
} - _REQUIRED_INPUTS - _OPTIONAL_INTEGER_INPUTS - _OPTIONAL_TEXT_INPUTS


def build_report_url(request, inputs: ROCalculationInputs) -> str:
    snapshot: dict[str, str | int | None] = {}
    for field in fields(inputs):
        value = getattr(inputs, field.name)
        snapshot[field.name] = str(value) if isinstance(value, Decimal) else value
    nonce = secrets.token_urlsafe(32)
    request.session["ro_calculator_pdf_report"] = {
        "nonce": nonce,
        "inputs": snapshot,
    }
    request.session.set_expiry(REPORT_TOKEN_MAX_AGE_SECONDS)
    token = signing.dumps(
        {"nonce": nonce},
        salt=REPORT_TOKEN_SALT,
        compress=True,
    )
    return f"{reverse('ro_calculator:report')}?token={token}"


def load_report_inputs(request, token: str) -> ROCalculationInputs:
    payload = signing.loads(
        token,
        salt=REPORT_TOKEN_SALT,
        max_age=REPORT_TOKEN_MAX_AGE_SECONDS,
    )
    if not isinstance(payload, dict) or set(payload) != {"nonce"}:
        raise ValueError("Le rapport ne contient pas les données attendues.")
    stored_snapshot = request.session.get("ro_calculator_pdf_report")
    if (
        not isinstance(stored_snapshot, dict)
        or not isinstance(stored_snapshot.get("nonce"), str)
        or not secrets.compare_digest(stored_snapshot["nonce"], payload["nonce"])
    ):
        raise ValueError("Les données du rapport ne sont plus disponibles dans cette session.")
    snapshot = stored_snapshot.get("inputs")
    expected_names = {field.name for field in fields(ROCalculationInputs)}
    if not isinstance(snapshot, dict) or set(snapshot) != expected_names:
        raise ValueError("Les entrées du rapport sont incomplètes.")

    parsed: dict[str, Any] = {}
    for name in _REQUIRED_INPUTS | _OPTIONAL_DECIMAL_INPUTS:
        value = snapshot[name]
        if name in _OPTIONAL_DECIMAL_INPUTS and value is None:
            parsed[name] = None
            continue
        if not isinstance(value, str):
            raise ValueError("Une entrée numérique du rapport n’est pas valide.")
        try:
            decimal_value = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError("Une entrée numérique du rapport n’est pas valide.") from exc
        if not decimal_value.is_finite():
            raise ValueError("Une entrée numérique du rapport n’est pas finie.")
        parsed[name] = decimal_value

    for name in _OPTIONAL_TEXT_INPUTS:
        value = snapshot[name]
        if value is not None and not isinstance(value, str):
            raise ValueError("Une entrée textuelle du rapport n’est pas valide.")
        parsed[name] = value

    for name in _OPTIONAL_INTEGER_INPUTS:
        value = snapshot[name]
        if value is not None and (
            not isinstance(value, int) or isinstance(value, bool) or value < 1
        ):
            raise ValueError("La configuration des tubes du rapport n’est pas valide.")
        parsed[name] = value

    return ROCalculationInputs(**parsed)


def _format(value: Decimal | int, places: int = 2) -> str:
    return f"{value:,.{places}f}".replace(",", " ").replace(".", ",")


def build_calculation_pdf(
    inputs: ROCalculationInputs,
    result: ROCalculationResult,
) -> bytes:
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="Rapport d’estimation RO - Alluro Hydraulics Engineering",
        author="Alluro Hydraulics Engineering",
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            textColor=colors.HexColor("#143746"),
            spaceAfter=8 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportSection",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#143746"),
            spaceBefore=5 * mm,
            spaceAfter=2 * mm,
        )
    )
    styles["BodyText"].leading = 14
    story = [
        Paragraph("Alluro Hydraulics Engineering", styles["Heading3"]),
        Paragraph("Rapport d’estimation indicative RO", styles["ReportTitle"]),
        Paragraph(
            f"Généré le {timezone.localtime().strftime('%d/%m/%Y à %H:%M')}. "
            "Ce document reprend les entrées fournies et les équations de présélection.",
            styles["BodyText"],
        ),
        Spacer(1, 4 * mm),
        Paragraph(
            "<b>Important :</b> estimation préliminaire, non contractuelle et "
            "non assimilable à une projection constructeur. Une validation par "
            "un ingénieur et les limites actuelles du fabricant sont requises.",
            styles["BodyText"],
        ),
    ]

    input_rows = [["Entrée", "Valeur", "Unité"]]
    input_labels = (
        ("permeate_flow_m3h", "Débit de perméat", "m³/h", 2),
        ("recovery_fraction", "Récupération", "%", 2),
        ("design_flux_lmh", "Flux moyen visé", "LMH", 2),
        ("element_area_m2", "Surface active par élément", "m²", 2),
        ("pump_pressure_rise_bar", "Hausse de pression pompe", "bar", 2),
        ("pump_efficiency_fraction", "Rendement pompe", "%", 2),
        ("motor_efficiency_fraction", "Rendement moteur", "%", 2),
        ("vfd_efficiency_fraction", "Rendement variateur", "%", 2),
        ("feed_tds_mg_l", "TDS alimentation", "mg/L", 2),
        ("permeate_tds_mg_l", "TDS perméat", "mg/L", 2),
        ("iron_mg_l", "Fer total", "mg/L", 2),
        ("manganese_mg_l", "Manganèse total", "mg/L", 2),
        ("boron_mg_l", "Bore", "mg/L", 2),
        ("toc_mg_l", "Carbone organique total", "mg/L", 2),
        ("free_chlorine_mg_l", "Chlore libre résiduel", "mg/L", 2),
        ("alkalinity_mg_l_as_caco3", "Alcalinité en CaCO3", "mg/L", 2),
        ("minimum_temperature_c", "Température minimale", "°C", 2),
        ("design_temperature_c", "Température de calcul", "°C", 2),
        ("maximum_temperature_c", "Température maximale", "°C", 2),
        ("feed_ph", "pH alimentation", "-", 2),
        ("sdi15", "SDI15", "-", 2),
        ("turbidity_ntu", "Turbidité", "NTU", 2),
    )
    for name, label, unit, places in input_labels:
        value = getattr(inputs, name)
        if value is not None:
            displayed = value * 100 if name.endswith("_fraction") else value
            input_rows.append([label, _format(displayed, places), unit])
    if inputs.elements_per_pressure_vessel is not None:
        input_rows.append(
            [
                "Éléments par tube sous pression",
                str(inputs.elements_per_pressure_vessel),
                "éléments/tube",
            ]
        )
    for name, label in (
        ("calcium_mg_l", "Calcium, Ca2+"),
        ("magnesium_mg_l", "Magnésium, Mg2+"),
        ("sodium_mg_l", "Sodium, Na+"),
        ("potassium_mg_l", "Potassium, K+"),
        ("barium_mg_l", "Baryum, Ba2+"),
        ("strontium_mg_l", "Strontium, Sr2+"),
        ("chloride_mg_l", "Chlorures, Cl-"),
        ("sulfate_mg_l", "Sulfates, SO4 2-"),
        ("bicarbonate_mg_l", "Bicarbonates, HCO3-"),
        ("carbonate_mg_l", "Carbonates, CO3 2-"),
        ("nitrate_mg_l", "Nitrates, NO3-"),
        ("fluoride_mg_l", "Fluorures, F-"),
        ("silica_mg_l", "Silice exprimée en SiO₂"),
    ):
        value = getattr(inputs, name)
        if value is not None:
            input_rows.append([label, _format(value, 2), "mg/L"])
    if inputs.feed_source is not None:
        source_labels = {
            "well": "Eau souterraine / forage",
            "surface": "Eau de surface",
            "seawater": "Eau de mer",
            "reuse": "Eau usée traitée / réutilisation",
            "other": "Autre",
        }
        input_rows.append(
            ["Origine de l’eau", escape(source_labels[inputs.feed_source]), "—"]
        )
    if inputs.pretreatment_type is not None:
        pretreatment_labels = {
            "media": "Filtration sur média",
            "cartridge": "Filtration cartouche",
            "uf_mf": "Microfiltration / ultrafiltration",
            "other": "Autre / à préciser",
        }
        input_rows.append(
            [
                "Prétraitement connu",
                escape(pretreatment_labels[inputs.pretreatment_type]),
                "—",
            ]
        )

    story.extend(
        [
            Paragraph("Entrées saisies", styles["ReportSection"]),
            _table(input_rows),
        ]
    )
    output_rows = [
        ["Résultat indicatif", "Valeur", "Unité"],
        ["Débit d’alimentation", _format(result.feed_flow_m3h), "m³/h"],
        ["Débit de concentrat", _format(result.concentrate_flow_m3h), "m³/h"],
        ["Nombre d’éléments estimé", str(result.element_count), "éléments"],
        [
            "Surface active installée estimée",
            _format(result.total_membrane_area_m2),
            "m²",
        ],
        ["Flux moyen après arrondi", _format(result.average_flux_lmh), "LMH"],
        [
            "Puissance estimée à l’arbre",
            _format(result.pump_shaft_power_kw),
            "kW",
        ],
        [
            "Puissance électrique estimée",
            _format(result.pump_electrical_power_kw),
            "kW",
        ],
        [
            "SEC estimée — pompe HP seule",
            _format(result.specific_energy_kwh_m3, 3),
            "kWh/m³",
        ],
    ]
    optional_results = (
        (
            result.estimated_pressure_vessel_count,
            "Nombre arithmétique estimé de tubes",
            "tubes",
            0,
        ),
        (
            result.feed_ideal_osmotic_pressure_bar,
            "Pression osmotique idéale estimée à l’alimentation",
            "bar",
            3,
        ),
        (
            result.ionic_charge_balance_error_percent,
            "Écart de bilan ionique",
            "%",
            2,
        ),
        (result.concentrate_tds_mg_l, "TDS estimé du concentrat", "mg/L", 1),
    )
    for value, label, unit, places in optional_results:
        if value is not None:
            output_rows.append([label, _format(value, places), unit])

    story.extend(
        [
            Paragraph("Résultats calculés", styles["ReportSection"]),
            _table(output_rows),
            Paragraph("Équations et périmètre", styles["ReportSection"]),
            Paragraph(
                "Qf = Qp / Y; Qc = Qf − Qp; N = ceil(Qp × 1 000 / (J × A)); "
                "P arbre = Qf × ΔP / (36 × ηpompe); Pel = P arbre / "
                "(ηmoteur × ηvariateur); SEC = Pel / Qp.",
                styles["BodyText"],
            ),
            Paragraph(
                "La pression osmotique éventuellement affichée est une "
                "approximation idéale de Van ’t Hoff calculée sur les ions saisis "
                "(π = R × T × Σc); elle ne constitue pas une NDP. L’écart de bilan "
                "ionique compare les charges cationiques et anioniques saisies. "
                "Aucun facteur d’activité, équilibre de spéciation, risque "
                "d’entartrage ou rendement membranaire n’est modélisé.",
                styles["BodyText"],
            ),
            Paragraph("Limites et validations requises", styles["ReportSection"]),
            Paragraph(
                "Aucune projection élément par élément, configuration d’étages, "
                "limite de débit par élément, courbe de pompe, NPSH, perte de "
                "charge réseau, récupération d’énergie, prétraitement, qualité "
                "garantie du perméat ou conformité du rejet n’est validée. "
                "La SEC ne couvre que la pompe HP estimée. Le nombre de tubes "
                "est un arrondi arithmétique fondé sur la configuration saisie.",
                styles["BodyText"],
            ),
            Paragraph(
                "Document généré automatiquement à partir des données saisies; "
                "il ne remplace ni les données constructeur à jour, ni une "
                "projection spécialisée, ni la revue d’un ingénieur.",
                styles["Italic"],
            ),
        ]
    )

    def draw_footer(canvas, _document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#53646b"))
        canvas.drawString(18 * mm, 10 * mm, "Alluro Hydraulics Engineering · Estimation indicative")
        canvas.drawRightString(192 * mm, 10 * mm, f"Page {_document.page}")
        canvas.restoreState()

    document.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    return output.getvalue()


def _table(rows: list[list[str]]) -> Table:
    table = Table(rows, colWidths=(86 * mm, 62 * mm, 26 * mm), repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eff1")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#143746")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cad4d6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table
