"""Currency conversion and historical-rate presentation."""

from datetime import date, timedelta
from decimal import Decimal

import plotly.graph_objects as go
import streamlit as st

from modules.frankfurter import (
    ExchangeRate,
    FrankfurterError,
    convert_amount,
    fetch_frankfurter_rates,
)
from streamlit_pages.charting import render_plotly_chart


CURRENCIES = ("EUR", "USD", "DZD")
PERIODS = {
    "3 mois": (90, None),
    "1 an": (365, "week"),
    "5 ans": (1826, "month"),
}


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_rates(
    base: str,
    quote: str,
    start_date: date | None = None,
    end_date: date | None = None,
    group: str | None = None,
) -> list[ExchangeRate]:
    return fetch_frankfurter_rates(
        base=base,
        quotes=(quote,),
        start_date=start_date,
        end_date=end_date,
        group=group,
    )


def _format_amount(value: Decimal, places: int = 2) -> str:
    return f"{value:,.{places}f}".replace(",", " ")


def render_currency_converter() -> None:
    st.header("Convertisseur de devises · USD / EUR / DZD")
    st.caption(
        "Taux de référence Frankfurter v2. Les sources publient une ou plusieurs "
        "observations par jour : ce service n’est pas une cotation intrajournalière."
    )
    left, middle, right = st.columns([1.2, 1, 1])
    with left:
        amount = st.number_input(
            "Montant à convertir",
            min_value=0.0,
            value=100.0,
            step=10.0,
            format="%.2f",
            key="currency-amount",
        )
    with middle:
        base = st.selectbox(
            "Devise source",
            CURRENCIES,
            index=0,
            key="currency-base",
        )
    with right:
        quote = st.selectbox(
            "Devise cible",
            CURRENCIES,
            index=2,
            key="currency-quote",
        )

    period_name = st.selectbox("Historique du taux", tuple(PERIODS), index=1)
    refresh_column, source_column = st.columns([1, 3])
    with refresh_column:
        refresh = st.button("Actualiser les taux", key="currency-refresh")
    with source_column:
        st.caption("Cache applicatif : 1 h · Source : frankfurter.dev")
    if refresh:
        _cached_rates.clear()

    if base == quote:
        st.metric("Montant converti", f"{_format_amount(Decimal(str(amount)))} {quote}")
        st.info("Choisissez deux devises différentes pour afficher un taux et son historique.")
        return

    try:
        latest_rows = _cached_rates(base, quote)
    except FrankfurterError as exc:
        st.error(f"Conversion indisponible : {exc}")
        return

    latest = max(latest_rows, key=lambda row: row.observation_date)
    converted = convert_amount(Decimal(str(amount)), latest.rate)
    metric_columns = st.columns(3)
    metric_columns[0].metric(
        f"Montant converti · {quote}",
        f"{_format_amount(converted)} {quote}",
    )
    metric_columns[1].metric(
        f"1 {base} en {quote}",
        _format_amount(latest.rate, 6),
    )
    metric_columns[2].metric(
        "Date de l’observation",
        latest.observation_date.strftime("%d/%m/%Y"),
    )

    days, group = PERIODS[period_name]
    today = date.today()
    try:
        history = _cached_rates(
            base,
            quote,
            today - timedelta(days=days),
            today,
            group,
        )
    except FrankfurterError as exc:
        st.warning(f"L’historique n’est pas disponible pour le moment : {exc}")
        return

    history = sorted(history, key=lambda row: row.observation_date)
    if latest.observation_date > history[-1].observation_date:
        history.append(latest)
    if len(history) > 1:
        variation_percent = (
            (latest.rate / history[0].rate) - Decimal("1")
        ) * Decimal("100")
        summary_columns = st.columns(3)
        summary_columns[0].metric(
            "Minimum sur la période",
            _format_amount(min(row.rate for row in history), 6),
        )
        summary_columns[1].metric(
            "Maximum sur la période",
            _format_amount(max(row.rate for row in history), 6),
        )
        summary_columns[2].metric(
            "Variation sur la période",
            f"{variation_percent:+.2f} %",
        )

    rate_chart = go.Figure(
        go.Scatter(
            x=[row.observation_date for row in history],
            y=[float(row.rate) for row in history],
            mode="lines+markers",
            line=dict(color="#045DCA", width=3),
            marker=dict(color="#27D3EA", size=5),
            hovertemplate=(
                f"%{{x|%d/%m/%Y}}<br>%{{y:.6f}} {quote} / {base}<extra></extra>"
            ),
            name=f"{quote} / {base}",
        )
    )
    rate_chart.update_layout(
        title=f"Évolution du taux · {quote} pour 1 {base}",
        xaxis_title="Date de publication",
        yaxis_title=f"{quote} / {base}",
        showlegend=False,
    )
    observed_rates = [float(row.rate) for row in history]
    observed_min = min(observed_rates)
    observed_max = max(observed_rates)
    padding = max((observed_max - observed_min) * 0.15, observed_max * 0.005)
    rate_chart.update_yaxes(range=[observed_min - padding, observed_max + padding])
    render_plotly_chart(rate_chart, key="currency-rate-history")
    st.caption(
        "L’axe vertical est ajusté à la plage observée. Les séries historiques "
        "sont des références publiées, pas des prix garantis "
        "de transaction. Pour une opération comptable ou contractuelle, confirmer "
        "le taux auprès de la source financière applicable. "
        "[Documentation Frankfurter](https://frankfurter.dev/)."
    )
