"""Compact, self-contained PDF reports for Streamlit engineering scenarios."""

from dataclasses import dataclass
from io import BytesIO
import math
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Flowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


STATUS_COLORS = {
    "green": "#16A34A",
    "orange": "#F59E0B",
    "red": "#DC2626",
}
NAVY = "#143746"
MUTED = "#53646B"


@dataclass(frozen=True)
class ChartSeries:
    name: str
    values: tuple[float, ...]
    color: str = NAVY


class ReportLineChart(Flowable):
    def __init__(self, series: tuple[ChartSeries, ...], width: float = 165 * mm):
        super().__init__()
        if not series or any(len(item.values) < 2 for item in series):
            raise ValueError("Each report chart series needs at least two values.")
        if len({len(item.values) for item in series}) != 1:
            raise ValueError("Report chart series must have equal lengths.")
        for item in series:
            if any(not math.isfinite(value) for value in item.values):
                raise ValueError("Report chart values must be finite.")
        self.series = series
        self.width = width
        self.height = 65 * mm

    def draw(self):
        canvas = self.canv
        left, bottom, top = 12 * mm, 12 * mm, 52 * mm
        right = self.width - 5 * mm
        values = [value for line in self.series for value in line.values]
        low, high = min(values), max(values)
        if high == low:
            high += 1
            low -= 1
        padding = (high - low) * 0.08
        low -= padding
        high += padding
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#CAD4D6"))
        canvas.line(left, bottom, right, bottom)
        canvas.line(left, bottom, left, top)
        for line in self.series:
            canvas.setStrokeColor(colors.HexColor(line.color))
            canvas.setLineWidth(1.8)
            points = []
            for index, value in enumerate(line.values):
                x = left + (right - left) * index / (len(line.values) - 1)
                y = bottom + (top - bottom) * (value - low) / (high - low)
                points.append((x, y))
            for start, end in zip(points, points[1:]):
                canvas.line(start[0], start[1], end[0], end[1])
        canvas.setFont("Helvetica", 8)
        legend_y = self.height - 5 * mm
        legend_x = left
        for line in self.series:
            canvas.setFillColor(colors.HexColor(line.color))
            canvas.rect(legend_x, legend_y - 1, 7 * mm, 2, fill=1, stroke=0)
            canvas.setFillColor(colors.HexColor(MUTED))
            canvas.drawString(legend_x + 9 * mm, legend_y - 3, line.name[:32])
            legend_x += min(70 * mm, 18 * mm + len(line.name) * 1.7 * mm)
        canvas.restoreState()


def build_pdf_report(
    *,
    title: str,
    rows: tuple[tuple[str, str, str, str], ...],
    notes: tuple[str, ...],
    chart_series: tuple[ChartSeries, ...] = (),
) -> bytes:
    """Build a labeled screening report; row tuples are label/value/unit/status."""
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=18 * mm,
        title=f"{title} - Alluro Hydraulics Engineering",
        author="Alluro Hydraulics Engineering",
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="AlluroReportTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            textColor=colors.HexColor(NAVY),
            spaceAfter=6 * mm,
        )
    )
    styles.add(
        ParagraphStyle(
            name="AlluroReportSection",
            parent=styles["Heading2"],
            textColor=colors.HexColor(NAVY),
            spaceBefore=5 * mm,
            spaceAfter=2 * mm,
        )
    )
    story = [
        Paragraph("Alluro Hydraulics Engineering", styles["Heading3"]),
        Paragraph(escape(title), styles["AlluroReportTitle"]),
        Paragraph(
            "<b>Rapport de présélection indicatif</b> — données de démonstration "
            "ou saisies par l’utilisateur, à valider par un ingénieur.",
            styles["BodyText"],
        ),
        Spacer(1, 4 * mm),
    ]
    table_rows = [["Indicateur", "Valeur", "Unité", "État"]]
    table_rows.extend(
        [
            escape(label),
            escape(value),
            escape(unit),
            escape(status.capitalize() if status else "—"),
        ]
        for label, value, unit, status in rows
    )
    table = Table(
        table_rows,
        colWidths=(70 * mm, 46 * mm, 25 * mm, 27 * mm),
        repeatRows=1,
    )
    table_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EFF1")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor(NAVY)),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CAD4D6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    for index, (_label, _value, _unit, status) in enumerate(rows, start=1):
        if status in STATUS_COLORS:
            table_style.append(
                (
                    "LINEBEFORE",
                    (3, index),
                    (3, index),
                    2.5,
                    colors.HexColor(STATUS_COLORS[status]),
                )
            )
    table.setStyle(TableStyle(table_style))
    story.extend([table, Paragraph("Notes et limites", styles["AlluroReportSection"])])
    story.extend(Paragraph(escape(note), styles["BodyText"]) for note in notes)
    if chart_series:
        story.append(Paragraph("Graphique de scénario", styles["AlluroReportSection"]))
        story.append(ReportLineChart(chart_series))

    def draw_footer(canvas, _document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawString(
            18 * mm,
            10 * mm,
            "Alluro Hydraulics Engineering · Résultat indicatif",
        )
        canvas.drawRightString(192 * mm, 10 * mm, f"Page {_document.page}")
        canvas.restoreState()

    document.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    return output.getvalue()
