"""Reusable Streamlit rendering for consistently styled Plotly figures."""

import plotly.graph_objects as go
import streamlit as st

from modules.chart_style import apply_alluro_chart_style


def render_plotly_chart(figure: go.Figure, *, key: str | None = None) -> None:
    st.plotly_chart(
        apply_alluro_chart_style(figure),
        width="stretch",
        key=key,
        config={"displaylogo": False, "responsive": True, "scrollZoom": True},
    )
