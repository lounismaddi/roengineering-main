"""Sonelgaz HTA billing scenario using the user-supplied tariff schedule."""

from decimal import Decimal
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from modules.sonelgaz_tariff import (
    HTA_TARIFFS,
    TARIFF_DECISION,
    TARIFF_EFFECTIVE_DATE,
    calculate_sonelgaz_bill,
    default_period_shares_percent,
    distribute_energy_by_shares,
    estimate_reactive_energy_kvarh,
)
from modules.water_quality import EnergyComparison
from streamlit_pages.charting import render_plotly_chart


SOURCE_PDF = (
    Path(__file__).resolve().parent.parent
    / "static"
    / "docs"
    / "references"
    / "tarification-sonelgaz-hta.pdf"
)


def _format_dzd(value: Decimal, places: int = 0) -> str:
    return f"{value:,.{places}f}".replace(",", " ")


def render_sonelgaz_tariff_simulation(
    comparison: EnergyComparison,
    permeate_flow_m3_h: float,
) -> None:
    with st.expander(
        "Simulation de facture Sonelgaz HTA · barème fourni",
        expanded=False,
    ):
        st.caption(
            f"Référence : {TARIFF_DECISION}, en vigueur dans le document au "
            f"{TARIFF_EFFECTIVE_DATE.strftime('%d/%m/%Y')}. "
            "Montants hors taxes ; validité actuelle à confirmer auprès de "
            "Sonelgaz/CREG avant tout chiffrage contractuel."
        )
        st.download_button(
            "Télécharger le PDF tarifaire fourni",
            data=SOURCE_PDF.read_bytes(),
            file_name="tarification-sonelgaz-hta.pdf",
            mime="application/pdf",
            key="sonelgaz-tariff-pdf",
        )
        tariff_code = st.selectbox(
            "Option tarifaire HTA",
            tuple(HTA_TARIFFS),
            format_func=lambda code: HTA_TARIFFS[code].label,
            key="sonelgaz-tariff-code",
        )
        tariff = HTA_TARIFFS[tariff_code]
        default_shares = default_period_shares_percent(tariff_code)

        power_columns = st.columns(3)
        with power_columns[0]:
            pmd_kw = st.number_input(
                "PMD · kW",
                min_value=0.0,
                max_value=15000.0,
                value=250.0,
                step=10.0,
                help="Puissance mise à disposition, limite de portée du document : 15 000 kW.",
            )
        with power_columns[1]:
            pma_kw = st.number_input(
                "PMA · kW",
                min_value=0.0,
                max_value=15000.0,
                value=220.0,
                step=10.0,
                help="Puissance maximale absorbée.",
            )
        with power_columns[2]:
            power_factor = st.number_input(
                "Facteur de puissance moyen · cos φ",
                min_value=0.1,
                max_value=1.0,
                value=0.90,
                step=0.01,
                format="%.2f",
            )

        operating_columns = st.columns(2)
        with operating_columns[0]:
            operating_hours_day = st.number_input(
                "Heures de marche · h/j",
                min_value=1,
                max_value=24,
                value=24,
                step=1,
            )
        with operating_columns[1]:
            operating_days_month = st.number_input(
                "Jours de marche · j/mois",
                min_value=1,
                max_value=31,
                value=30,
                step=1,
            )
        st.caption(
            "Les puissances, le cos φ et la durée de marche sont des hypothèses "
            "modifiables. Remplacez-les par les données du site et du compteur."
        )

        st.markdown("**Répartition estimée de l’énergie active par période · %**")
        share_columns = st.columns(len(tariff.energy_rates_dzd_kwh))
        shares: dict[str, int] = {}
        for column, period in zip(share_columns, tariff.energy_rates_dzd_kwh):
            with column:
                shares[period] = st.number_input(
                    f"{period} · %",
                    min_value=0,
                    max_value=100,
                    value=default_shares[period],
                    step=1,
                    key=f"sonelgaz-share-{tariff_code}-{period}",
                )
        st.caption(
            "Par défaut, la consommation est répartie uniformément entre les postes. "
            "Remplacez cette hypothèse par le profil réel de consommation."
        )

        monthly_production_m3 = (
            permeate_flow_m3_h * operating_hours_day * operating_days_month
        )
        chart_rows: list[tuple[str, Decimal, Decimal, Decimal, Decimal]] = []
        bill_rows = []
        try:
            for scenario in (comparison.without_erd, comparison.with_erd):
                monthly_energy_kwh = (
                    Decimal(str(scenario.specific_energy_kwh_m3))
                    * Decimal(str(monthly_production_m3))
                )
                energy_profile = distribute_energy_by_shares(
                    monthly_energy_kwh,
                    shares,
                )
                reactive_energy_kvarh = estimate_reactive_energy_kvarh(
                    monthly_energy_kwh,
                    power_factor,
                )
                bill = calculate_sonelgaz_bill(
                    tariff_code=tariff_code,
                    energy_kwh_by_period=energy_profile,
                    pmd_kw=pmd_kw,
                    pma_kw=pma_kw,
                    reactive_energy_kvarh=reactive_energy_kvarh,
                )
                unit_cost = bill.total_dzd / Decimal(str(monthly_production_m3))
                bill_rows.append((scenario.name, bill, unit_cost))
                chart_rows.append(
                    (
                        scenario.name,
                        bill.active_energy_cost_dzd,
                        bill.pmd_charge_dzd + bill.pma_charge_dzd,
                        bill.fixed_charge_dzd,
                        bill.reactive_adjustment_dzd,
                    )
                )
        except (TypeError, ValueError) as exc:
            st.error(f"Vérifiez les entrées de la simulation Sonelgaz : {exc}")
            return

        result_columns = st.columns(2)
        for column, (name, bill, unit_cost) in zip(result_columns, bill_rows):
            with column:
                st.subheader(name)
                st.metric("Facture mensuelle estimée · DZD", _format_dzd(bill.total_dzd))
                st.metric("Coût complet estimé · DZD/m³", _format_dzd(unit_cost, 2))
                st.caption(
                    f"Énergie active : {_format_dzd(bill.active_energy_cost_dzd)} DZD · "
                    f"Réactif : {_format_dzd(bill.reactive_adjustment_dzd, 2)} DZD"
                )

        saving = bill_rows[0][1].total_dzd - bill_rows[1][1].total_dzd
        status = "green" if saving >= 0 else "orange"
        status_text = (
            "La facture estimée baisse avec l’ERD / PX."
            if saving >= 0
            else "La facture estimée ne baisse pas avec les hypothèses saisies."
        )
        st.markdown(
            f'<span class="alluro-status {status}">{status_text}</span>',
            unsafe_allow_html=True,
        )

        breakdown = go.Figure()
        for label, index, color, adjustment in (
            ("Énergie active", 1, "#045DCA", "all"),
            ("Puissance PMD + PMA", 2, "#079ADF", "all"),
            ("Redevance fixe", 3, "#143746", "all"),
            ("Malus réactif", 4, "#DC2626", "positive"),
            ("Bonus réactif", 4, "#16A34A", "negative"),
        ):
            breakdown.add_trace(
                go.Bar(
                    name=label,
                    x=[row[0] for row in chart_rows],
                    y=[
                        float(row[index])
                        if adjustment == "all"
                        else max(float(row[index]), 0.0)
                        if adjustment == "positive"
                        else min(float(row[index]), 0.0)
                        for row in chart_rows
                    ],
                    marker_color=color,
                )
            )
        breakdown.update_layout(
            title="Décomposition de facture estimée · DZD/mois",
            yaxis_title="DZD/mois · hors taxes",
            barmode="relative",
        )
        render_plotly_chart(breakdown, key="sonelgaz-bill-breakdown")
