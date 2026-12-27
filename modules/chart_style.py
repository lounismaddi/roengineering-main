"""Shared Alluro styling for interactive Plotly figures."""

from plotly.graph_objects import Figure


ALLURO_CHART_COLORS = (
    "#045DCA",
    "#079ADF",
    "#27D3EA",
    "#143746",
    "#16A34A",
    "#F59E0B",
    "#DC2626",
)


def apply_alluro_chart_style(figure: Figure) -> Figure:
    """Apply common typography, axes, hover, and spacing without changing the data."""
    figure.update_layout(
        template="plotly_white",
        colorway=list(ALLURO_CHART_COLORS),
        font=dict(
            family='Inter, "Segoe UI", Arial, sans-serif',
            size=13,
            color="#0A1F44",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        title_font=dict(size=18, color="#0A1F44"),
        title_x=0.02,
        title_xanchor="left",
        margin=dict(l=48, r=24, t=76, b=48),
        hoverlabel=dict(
            bgcolor="#0A1F44",
            bordercolor="#045DCA",
            font=dict(color="#FFFFFF", size=12),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(255,255,255,0.82)",
        ),
    )
    axis_style = {
        "showgrid": True,
        "gridcolor": "#E7EDF5",
        "zerolinecolor": "#C9D5E4",
        "linecolor": "#D9E4F2",
        "tickfont": dict(color="#52627A", size=11),
        "title_font": dict(color="#52627A", size=12),
    }
    figure.update_xaxes(**axis_style)
    figure.update_yaxes(**axis_style)
    return figure
