"""Alluro Hydraulics Engineering — optional Streamlit engineering workbench."""

from datetime import date
import os
from pathlib import Path
import time

from decimal import Decimal

import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

from modules.currency import (
    COST_CURRENCY,
    EUR_TO_DZD_REFERENCE_RATE,
    convert_eur_to_dzd,
)
from modules.gemini_assistant import (
    ASK_MODE,
    BUILD_MODE,
    MAX_QUESTION_LENGTH,
    GeminiAssistantError,
    generate_engineering_response,
)
from modules.evm_risks import assess_sdi15, calculate_risk_score, simulate_evm
from modules.hydraulics import calculate_pipe_losses
from modules.pdf_export import ChartSeries, STATUS_COLORS, build_pdf_report
from modules.water_quality import (
    ION_DATA,
    calculate_ion_balance,
    calculate_pretreatment,
    calculate_scaling_indices,
    compare_energy_scenarios,
)
from streamlit_pages.charting import render_plotly_chart
from streamlit_pages.currency import render_currency_converter
from streamlit_pages.legacy import (
    render_evm_dashboard,
    render_home,
    render_methodology,
    render_osmosis,
    render_p6_schedule,
    render_ro_calculator,
    render_simulation_3d,
)
from streamlit_pages.sonelgaz import render_sonelgaz_tariff_simulation

STATIC_IMAGE_DIR = Path(__file__).resolve().parent / "static" / "img"
ALLURO_WORDMARK_PATH = STATIC_IMAGE_DIR / "logo-alluro.png"
ALLURO_SYMBOL_PATH = STATIC_IMAGE_DIR / "logo-initial.png"

st.set_page_config(
    page_title="Alluro Hydraulics Engineering",
    page_icon=str(ALLURO_SYMBOL_PATH),
    layout="wide",
    initial_sidebar_state="auto",
)

STATUS_LABELS = {
    "green": "Vert · conforme / normal",
    "orange": "Orange · vigilance / limite",
    "red": "Rouge · risque / dépassement",
}

PAGE_NAMES = (
    "Accueil",
    "Engineering",
    "Osmose inverse",
    "Simulateur d’ouvrage",
    "Planning P6",
    "Calculateur RO",
    "Pilotage EVM",
    "Qualité de l’eau",
    "Prétraitement · Jar Test",
    "Énergie & OpEx",
    "Risques",
    "Approvisionnements FAT/SAT",
    "Calculateur hydraulique",
    "Taux de change",
    "Méthodologie & limites",
)

NAV_GROUPS = (
    ("ESPACE", ("Accueil",)),
    (
        "ÉTUDES & PROCÉDÉ",
        (
            "Osmose inverse",
            "Calculateur RO",
            "Qualité de l’eau",
            "Prétraitement · Jar Test",
            "Énergie & OpEx",
            "Simulateur d’ouvrage",
            "Calculateur hydraulique",
        ),
    ),
    (
        "ENGINEERING · GESTION DE PROJET",
        (
            "Engineering",
            "Planning P6",
            "Pilotage EVM",
            "Risques",
            "Approvisionnements FAT/SAT",
        ),
    ),
    ("RÉFÉRENCES", ("Taux de change", "Méthodologie & limites")),
)


def set_current_page(target: str) -> None:
    st.session_state["module_navigation"] = target


def toggle_ai_assistant() -> None:
    st.session_state["alluro_ai_open"] = not st.session_state.get(
        "alluro_ai_open", False
    )


def get_gemini_configuration() -> tuple[str, str]:
    load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip()
    try:
        secrets = st.secrets
    except StreamlitSecretNotFoundError:
        secrets = {}
    api_key = api_key or str(secrets.get("GEMINI_API_KEY", "")).strip()
    model = model or str(secrets.get("GEMINI_MODEL", "")).strip()
    return api_key, model or "gemini-3.8-flash"


def render_ai_assistant(current_page: str) -> None:
    api_key, model = get_gemini_configuration()
    with st.container(border=True):
        st.subheader("Ask IA · Gemini")
        st.caption(
            f"Module actif : {current_page}. Choisissez une question ou un "
            "brouillon de livrable à préparer."
        )
        st.info(
            "Seuls votre demande, le mode choisi, le nom du module et les "
            "derniers échanges sont envoyés à Google Gemini. Les formulaires "
            "et calculs de la page ne sont pas joints automatiquement. "
            "N’incluez pas d’informations confidentielles."
        )
        if not api_key:
            st.warning(
                "Gemini n’est pas configuré. Ajoutez GEMINI_API_KEY côté "
                "serveur ou dans les secrets Streamlit pour activer l’assistant."
            )

        if "alluro_ai_messages" not in st.session_state:
            st.session_state["alluro_ai_messages"] = []
        messages = st.session_state["alluro_ai_messages"]
        for message in messages[-6:]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        with st.form("alluro-gemini-assistant-form"):
            mode_label = st.radio(
                "Mode",
                ("Ask IA", "Build with IA"),
                horizontal=True,
                key="alluro-ai-mode",
            )
            question = st.text_area(
                "Votre demande",
                max_chars=MAX_QUESTION_LENGTH,
                height=110,
                key=f"alluro-ai-question-{len(messages) // 2}",
                help=(
                    "Ask IA répond à une question. Build with IA prépare un "
                    "brouillon structuré à partir de votre description."
                ),
            )
            submitted = st.form_submit_button(
                "Envoyer à Gemini",
                type="primary",
                disabled=not api_key,
            )

        if not submitted:
            return
        if not question.strip():
            st.error("Saisissez une question ou une demande avant l’envoi.")
            return

        now = time.time()
        request_times = [
            timestamp
            for timestamp in st.session_state.get("alluro_ai_request_times", [])
            if isinstance(timestamp, (int, float)) and now - timestamp < 3600
        ]
        if len(request_times) >= 3:
            st.error(
                "La limite de trois demandes par heure pour cette session est "
                "atteinte. Réessayez plus tard."
            )
            return

        st.session_state["alluro_ai_request_times"] = request_times + [now]
        mode = ASK_MODE if mode_label == "Ask IA" else BUILD_MODE
        try:
            with st.spinner("Gemini prépare une réponse préliminaire…"):
                answer = generate_engineering_response(
                    api_key=api_key,
                    model=model,
                    current_page=current_page,
                    mode=mode,
                    question=question,
                    history=messages,
                )
        except (GeminiAssistantError, ValueError) as exc:
            st.error(str(exc))
            return

        messages.extend(
            (
                {
                    "role": "user",
                    "page": current_page,
                    "content": question.strip(),
                },
                {
                    "role": "assistant",
                    "page": current_page,
                    "content": answer,
                },
            )
        )
        st.session_state["alluro_ai_messages"] = messages[-12:]
        st.session_state["alluro_ai_open"] = True
        st.rerun()


st.markdown(
    """
    <style>
      :root {
        --alluro-ink: #0A1F44;
        --alluro-primary: #045DCA;
        --alluro-blue: #079ADF;
        --alluro-cyan: #27D3EA;
        --alluro-muted: #52627A;
        --alluro-border: #D9E4F2;
        --alluro-surface: rgba(255, 255, 255, 0.78);
        --alluro-canvas: #EAF3FA;
        --alluro-glass-border: rgba(255, 255, 255, 0.86);
        --alluro-glass-shadow: 0 14px 36px rgba(10, 31, 68, 0.09);
        --alluro-green: #16A34A;
        --alluro-orange: #F59E0B;
        --alluro-red: #DC2626;
      }
      .stApp, [data-testid="stAppViewContainer"] {
        color: var(--alluro-ink);
        background:
          radial-gradient(ellipse at 92% 3%, rgba(39, 211, 234, 0.14), transparent 34rem),
          radial-gradient(ellipse at 8% 38%, rgba(4, 93, 202, 0.08), transparent 38rem),
          var(--alluro-canvas);
        font-family: Inter, "Segoe UI", Arial, sans-serif;
      }
      [data-testid="stMainBlockContainer"] {
        max-width: 1480px;
        padding: 1rem clamp(1rem, 3vw, 3rem) 3.5rem;
      }
      [data-testid="stHeader"] { background: transparent; }
      [data-testid="stDeployButton"] { display: none; }
      [data-testid="stMainBlockContainer"] h1,
      [data-testid="stMainBlockContainer"] h2,
      [data-testid="stMainBlockContainer"] h3 {
        color: var(--alluro-ink);
        letter-spacing: -0.025em;
      }
      [data-testid="stMainBlockContainer"] h1 {
        font-size: clamp(2rem, 4vw, 3rem);
        line-height: 1.08;
        font-weight: 720;
      }
      [data-testid="stMainBlockContainer"] h2 {
        font-size: clamp(1.45rem, 2.5vw, 2rem);
        margin-top: 1.5rem;
      }
      [data-testid="stMainBlockContainer"] p,
      [data-testid="stMainBlockContainer"] li {
        line-height: 1.65;
      }
      [data-testid="stSidebar"] {
        background:
          radial-gradient(ellipse at 18% 0%, rgba(39, 211, 234, 0.1), transparent 22rem),
          linear-gradient(165deg, #0A1F44 0%, #102D53 100%);
        border-right: 1px solid rgba(255, 255, 255, 0.1);
        box-shadow: 12px 0 34px rgba(10, 31, 68, 0.12);
      }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #E7EEF8;
      }
      [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #B8C8DC;
      }
      [data-testid="stSidebarHeader"] {
        position: sticky !important;
        top: 0;
        z-index: 20;
        background:
          radial-gradient(ellipse at 18% 0%, rgba(39, 211, 234, 0.1), transparent 16rem),
          #0A1F44;
      }
      [data-testid="stSidebar"] .stButton { margin: 0; }
      [data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] {
        min-height: 2.55rem;
        justify-content: flex-start;
        border: 1px solid transparent;
        border-radius: 11px;
        padding-inline: 0.8rem;
        color: #E7EEF8;
        background: transparent;
        text-align: left;
        font-size: 0.88rem;
        font-weight: 600;
        transition: background-color 150ms ease, border-color 150ms ease, transform 150ms ease;
      }
      [data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover {
        border-color: rgba(255, 255, 255, 0.1);
        color: #FFFFFF;
        background: rgba(255, 255, 255, 0.075);
        transform: translateX(2px);
      }
      [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {
        min-height: 2.55rem;
        justify-content: flex-start;
        border: 1px solid rgba(39, 211, 234, 0.3);
        border-inline-start: 3px solid var(--alluro-cyan);
        border-radius: 11px;
        padding-inline: 0.8rem;
        color: #FFFFFF;
        background: linear-gradient(105deg, rgba(4, 93, 202, 0.56), rgba(7, 154, 223, 0.2));
        text-align: left;
        font-size: 0.88rem;
        font-weight: 700;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
      }
      [data-testid="stSidebar"] [data-testid="stBaseButton-primary"]:hover {
        border-color: rgba(39, 211, 234, 0.55);
        background: linear-gradient(105deg, rgba(4, 93, 202, 0.7), rgba(7, 154, 223, 0.3));
      }
      [data-testid="stSidebarCollapseButton"],
      [data-testid="stSidebarCollapseButton"] button,
      [data-testid="stSidebar"] button[kind="headerNoPadding"],
      [data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"] {
        display: flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        z-index: 5;
        width: 2.45rem;
        min-width: 2.45rem;
        height: 2.45rem;
        min-height: 2.45rem;
        border: 1px solid rgba(39, 211, 234, 0.48) !important;
        border-radius: 11px !important;
        color: #FFFFFF !important;
        background: rgba(255, 255, 255, 0.16) !important;
        box-shadow: 0 5px 16px rgba(0, 0, 0, 0.2);
        transition: background-color 150ms ease, border-color 150ms ease;
      }
      [data-testid="stSidebarCollapseButton"]:hover,
      [data-testid="stSidebarCollapseButton"] button:hover,
      [data-testid="stSidebar"] button[kind="headerNoPadding"]:hover,
      [data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"]:hover {
        border-color: #27D3EA !important;
        color: #FFFFFF !important;
        background: rgba(39, 211, 234, 0.24) !important;
      }
      [data-testid="stSidebarCollapseButton"] svg,
      [data-testid="stSidebar"] button[kind="headerNoPadding"] svg,
      [data-testid="stSidebar"] button[data-testid="stBaseButton-headerNoPadding"] svg {
        width: 1.15rem;
        height: 1.15rem;
        color: currentColor !important;
        fill: currentColor;
        opacity: 1 !important;
      }
      button[data-testid="collapsedControl"],
      button[data-testid="stExpandSidebarButton"] {
        display: flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        z-index: 1001;
        width: 2.45rem;
        min-width: 2.45rem;
        height: 2.45rem;
        min-height: 2.45rem;
        border: 1px solid rgba(255, 255, 255, 0.8);
        border-radius: 11px;
        color: var(--alluro-ink);
        background: rgba(255, 255, 255, 0.94);
        box-shadow: 0 6px 20px rgba(10, 31, 68, 0.15);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        transition: background-color 150ms ease, transform 150ms ease;
      }
      button[data-testid="collapsedControl"] svg,
      button[data-testid="stExpandSidebarButton"] svg {
        width: 1.15rem;
        height: 1.15rem;
        color: currentColor !important;
        fill: currentColor;
        opacity: 1 !important;
      }
      button[data-testid="collapsedControl"]:hover,
      button[data-testid="stExpandSidebarButton"]:hover {
        color: var(--alluro-primary);
        background: #FFFFFF;
        transform: translateY(-1px);
      }
      .st-key-alluro-sidebar-brand {
        padding: 0.55rem 0 1.15rem;
        border-bottom: 1px solid rgba(255, 255, 255, 0.12);
        margin-bottom: 0.8rem;
      }
      .st-key-alluro-sidebar-brand [data-testid="stImage"] {
        padding: 0.28rem;
        border: 1px solid rgba(255, 255, 255, 0.6);
        border-radius: 10px;
        background: #FFFFFF;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.16);
      }
      .alluro-brand-name {
        color: #FFFFFF;
        font-size: 0.95rem;
        font-weight: 750;
        letter-spacing: 0.02em;
      }
      .alluro-brand-subtitle {
        display: block;
        margin-top: 0.12rem;
        color: #B8C8DC;
        font-size: 0.65rem;
        font-weight: 600;
        letter-spacing: 0.11em;
      }
      .alluro-nav-group {
        margin: 1.15rem 0 0.45rem;
        color: #9EB9DA;
        font-size: 0.64rem;
        font-weight: 750;
        letter-spacing: 0.14em;
      }
      .alluro-side-footer {
        padding: 0.9rem 0.65rem 0;
        border-top: 1px solid rgba(255, 255, 255, 0.12);
        margin-top: 1.15rem;
        color: #AFC2DC;
        font-size: 0.72rem;
        line-height: 1.6;
      }
      .st-key-alluro-app-header {
        padding: 0.45rem 1rem;
        border: 1px solid var(--alluro-glass-border);
        border-radius: 16px;
        margin-bottom: 1.8rem;
        background: rgba(255, 255, 255, 0.65);
        box-shadow: var(--alluro-glass-shadow);
        backdrop-filter: blur(18px) saturate(145%);
        -webkit-backdrop-filter: blur(18px) saturate(145%);
      }
      .st-key-alluro-app-header [data-testid="stImage"] img {
        width: auto !important;
        max-width: 100%;
        max-height: 72px;
        object-fit: contain;
      }
      .alluro-appbar-context {
        color: var(--alluro-muted);
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        text-align: right;
      }
      .alluro-home-hero {
        display: grid;
        grid-template-columns: minmax(0, 1.4fr) minmax(240px, 0.7fr);
        align-items: stretch;
        gap: clamp(1.5rem, 5vw, 4rem);
        overflow: hidden;
        padding: clamp(1.5rem, 4vw, 3rem);
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 22px;
        color: #FFFFFF;
        background:
          radial-gradient(ellipse at 85% 12%, rgba(39, 211, 234, 0.2), transparent 22rem),
          linear-gradient(135deg, #0A1F44, #123E68);
        box-shadow: 0 24px 60px rgba(10, 31, 68, 0.22);
      }
      .alluro-home-hero h1 {
        max-width: 800px;
        margin: 0.75rem 0 1rem;
        color: #FFFFFF !important;
        font-size: clamp(2.2rem, 5vw, 4.1rem) !important;
        line-height: 1.04 !important;
      }
      .alluro-home-hero p {
        max-width: 680px;
        color: #D9E4F2;
        font-size: 1.05rem;
      }
      .alluro-hero-kicker {
        color: #72D6EA;
        font-size: 0.72rem;
        font-weight: 750;
        letter-spacing: 0.14em;
      }
      .alluro-hero-workflow {
        display: grid;
        align-content: center;
        gap: 0.85rem;
        padding: 1.25rem;
        border: 1px solid rgba(255, 255, 255, 0.25);
        border-radius: 16px;
        background: rgba(255, 255, 255, 0.09);
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.1);
        backdrop-filter: blur(12px);
      }
      .alluro-hero-workflow-title {
        margin-bottom: 0.35rem;
        color: #AFC2DC;
        font-size: 0.68rem;
        font-weight: 750;
        letter-spacing: 0.12em;
      }
      .alluro-workflow-step {
        display: grid;
        grid-template-columns: 2rem 1fr;
        align-items: center;
        gap: 0.7rem;
        color: #FFFFFF;
        font-weight: 650;
      }
      .alluro-workflow-step span {
        display: grid;
        width: 1.8rem;
        height: 1.8rem;
        place-items: center;
        border: 1px solid #4D6D97;
        border-radius: 50%;
        color: #72D6EA;
        font-size: 0.75rem;
      }
      .alluro-workflow-line {
        width: 1px;
        height: 0.8rem;
        margin-left: 0.9rem;
        background: #4D6D97;
      }
      .alluro-home-intro {
        max-width: 780px;
        margin: 1.5rem 0 0.5rem;
        color: var(--alluro-muted);
        font-size: 1.02rem;
      }
      .alluro-module-index {
        margin-bottom: 0.55rem;
        color: var(--alluro-primary);
        font-size: 0.7rem;
        font-weight: 750;
        letter-spacing: 0.11em;
        text-transform: uppercase;
      }
      .alluro-note {
        border: 1px solid rgba(4, 93, 202, 0.15);
        border-inline-start: 4px solid var(--alluro-primary);
        border-radius: 14px;
        padding: 0.85rem 1rem;
        margin: 0.75rem 0 1.25rem;
        color: var(--alluro-ink);
        background: rgba(255, 255, 255, 0.66);
        line-height: 1.6;
        box-shadow: 0 8px 24px rgba(10, 31, 68, 0.055);
        backdrop-filter: blur(12px) saturate(140%);
        -webkit-backdrop-filter: blur(12px) saturate(140%);
      }
      .alluro-status {
        display: inline-block;
        padding: 0.35rem 0.65rem;
        border-radius: 6px;
        font-weight: 650;
        color: var(--alluro-ink);
        border: 1px solid var(--alluro-border);
        border-inline-start-width: 5px;
      }
      .alluro-status.green { border-inline-start-color: var(--alluro-green); }
      .alluro-status.orange { border-inline-start-color: var(--alluro-orange); }
      .alluro-status.red { border-inline-start-color: var(--alluro-red); }
      [data-testid="stMetric"] {
        min-height: 7rem;
        padding: 1rem 1.15rem;
        border: 1px solid var(--alluro-glass-border);
        border-radius: 18px;
        background: var(--alluro-surface);
        box-shadow: var(--alluro-glass-shadow);
        backdrop-filter: blur(14px) saturate(140%);
        -webkit-backdrop-filter: blur(14px) saturate(140%);
      }
      [data-testid="stMetricLabel"] {
        color: var(--alluro-muted);
        font-size: 0.84rem;
        font-weight: 650;
      }
      [data-testid="stMetricValue"] {
        color: var(--alluro-ink);
        font-variant-numeric: tabular-nums;
      }
      [data-testid="stPlotlyChart"],
      [data-testid="stDataFrame"],
      [data-testid="stDataEditor"] {
        overflow: hidden;
        border: 1px solid rgba(255, 255, 255, 0.8);
        border-radius: 16px;
        box-shadow: 0 10px 28px rgba(10, 31, 68, 0.065);
      }
      [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: var(--alluro-glass-border);
        border-radius: 18px;
        background: var(--alluro-surface);
        box-shadow: 0 12px 30px rgba(10, 31, 68, 0.07);
        backdrop-filter: blur(14px) saturate(140%);
        -webkit-backdrop-filter: blur(14px) saturate(140%);
      }
      [data-testid="stMainBlockContainer"] .stButton > button,
      [data-testid="stMainBlockContainer"] [data-testid="stDownloadButton"] > button {
        min-height: 2.75rem;
        border-radius: 11px;
        font-weight: 650;
        transition: border-color 160ms ease, background-color 160ms ease, transform 160ms ease;
      }
      [data-testid="stMainBlockContainer"] [data-testid="stBaseButton-primary"] {
        border-color: var(--alluro-primary);
        color: #FFFFFF;
        background: var(--alluro-primary);
      }
      [data-testid="stMainBlockContainer"] [data-testid="stBaseButton-primary"]:hover {
        border-color: var(--alluro-ink);
        background: var(--alluro-ink);
        transform: translateY(-1px);
      }
      input, textarea, [data-baseweb="select"] > div {
        border-radius: 7px !important;
      }
      button:focus-visible, input:focus-visible, textarea:focus-visible,
      [role="combobox"]:focus-visible {
        outline: 3px solid var(--alluro-cyan) !important;
        outline-offset: 2px !important;
      }
      @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
          scroll-behavior: auto !important;
          transition-duration: 0.01ms !important;
          animation-duration: 0.01ms !important;
          animation-iteration-count: 1 !important;
        }
      }
      @media (max-width: 760px) {
        [data-testid="stMainBlockContainer"] {
          padding: 0.75rem 1rem 2rem;
        }
        .st-key-alluro-app-header {
          padding: 0.45rem 0.75rem;
          margin-bottom: 1.25rem;
        }
        .st-key-alluro-app-header [data-testid="stImage"] img {
          max-height: 56px;
        }
        .alluro-appbar-context { text-align: left; }
        [data-testid="stMetric"] { min-height: 5.5rem; }
        .alluro-home-hero { grid-template-columns: 1fr; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def show_status(status: str, label: str | None = None) -> None:
    text = label or STATUS_LABELS[status]
    st.markdown(
        f'<span class="alluro-status {status}">{text}</span>',
        unsafe_allow_html=True,
    )


def show_demo_notice() -> None:
    st.markdown(
        '<div class="alluro-note"><strong>Démonstration indicative.</strong> '
        "Les valeurs initiales sont des exemples modifiables ; elles ne "
        "constituent ni des données de site ni une base de conception.</div>",
        unsafe_allow_html=True,
    )


def render_engineering() -> None:
    st.header("Engineering")
    show_demo_notice()
    st.write(
        "Parcours d’ingénierie RO organisé par lots, du procédé à la mise en "
        "service. Les liens ouvrent les outils déjà intégrés à l’application; "
        "les limites et études restant à réaliser sont précisées par domaine."
    )
    sections = (
        (
            "1. Études de procédés et dimensionnement",
            (
                "Bilan massique et hydraulique : débits d’eau brute, de perméat "
                "et de concentrat, ainsi que taux de récupération.",
                "Prétraitement : coagulation/floculation, DAF, filtres sable ou "
                "bicouche, UF et dosage des réactifs selon les analyses.",
                "Train RO et post-traitement : membranes, surface, rejet en sel, "
                "pressure vessels, une ou deux passes, reminéralisation et désinfection.",
                "Récupération d’énergie : comparer les scénarios avec et sans ERD/PX "
                "et suivre la consommation spécifique.",
            ),
            (
                "Calculateur RO",
                "Qualité de l’eau",
                "Prétraitement · Jar Test",
                "Énergie & OpEx",
                "Osmose inverse",
            ),
            "Les outils actuels sont des présélections et ne se connectent pas à "
            "WAVE, IMSDesign ou ROSA. Les repères fournis de 40–50 % de récupération "
            "et 55–70 bar (base à confirmer : barg ou bara) ne sont pas des limites "
            "de conception; vérifier la projection membrane et les données de site.",
        ),
        (
            "2. Ingénierie mécanique et tuyauterie",
            (
                "Présélectionner les matériaux selon pression, chlorures, température "
                "et référentiel : super duplex 2507, duplex 2205, PRV ou PEHD.",
                "Spécifier pompes HP, pompes de gavage et équipements de nettoyage CIP "
                "à partir des besoins et courbes fournisseur.",
                "Préparer P&ID, implantation des skids et isométriques de tuyauterie.",
            ),
            ("Calculateur hydraulique", "Simulateur d’ouvrage", "Calculateur RO"),
            "L’application propose des pertes de charge et une maquette de skid; "
            "elle ne génère pas de P&ID/isométriques et ne valide pas les matériaux, "
            "pompes ou équipements CIP.",
        ),
        (
            "3. Génie civil, prise d’eau et rejet marin",
            (
                "Comparer prise en mer ouverte et forages côtiers selon site, "
                "topographie, géotechnique et qualité de ressource.",
                "Étudier l’émissaire, les diffuseurs et la dispersion du concentrat "
                "avec les contraintes environnementales locales.",
                "Prévoir bassins, bâtiment, réservoirs et rétention des réactifs; "
                "vérifier corrosion, niveaux d’eau, crues et séismicité.",
            ),
            ("Simulateur d’ouvrage", "Osmose inverse"),
            "La maquette 3D est illustrative; aucun calcul de fondation, ouvrage "
            "marin ou dispersion de saumure n’est réalisé. Les études de site et "
            "la vérification par ingénieur habilité restent nécessaires.",
        ),
        (
            "4. Électricité, instrumentation et automatisme",
            (
                "Cadrer alimentation HT/MT, transformateurs et VFD des équipements "
                "tournants à partir du bilan de puissance.",
                "Définir les mesures en ligne : conductivité/TDS, turbidité, SDI, "
                "pH, ORP, débits et pressions différentielles.",
                "Spécifier les séquences PLC/SCADA : démarrage, rinçage au perméat, "
                "alarmes et déclenchement des procédures CIP.",
            ),
            ("Énergie & OpEx", "Qualité de l’eau", "Calculateur RO"),
            "Les outils exposent des paramètres de calcul et de suivi; les études "
            "de sélectivité électrique, listes E/S et programmes PLC/SCADA ne sont "
            "pas encore automatisés.",
        ),
        (
            "5. Gestion de projet et mise en service",
            (
                "Coordonner cahier des charges, revues fournisseurs et interfaces "
                "entre lots process, génie civil et électricité.",
                "Piloter planning, indicateurs EVM, risques, approvisionnements "
                "et jalons FAT/SAT.",
                "Planifier étanchéité, rinçage, chargement des membranes et essais "
                "de performance; normaliser débit, salinité et consommation.",
            ),
            (
                "Planning P6",
                "Pilotage EVM",
                "Risques",
                "Approvisionnements FAT/SAT",
            ),
            "L’application fournit des outils de planning et de suivi; un protocole "
            "complet de commissioning, critères de réception et normalisation des "
            "performances reste à établir pour chaque projet.",
        ),
    )
    for section_index, (title, scope, module_names, limit) in enumerate(sections):
        with st.container(border=True):
            details_column, tools_column = st.columns([1.7, 1])
            with details_column:
                st.subheader(title)
                st.markdown("\n".join(f"- {item}" for item in scope))
                st.caption(limit)
            with tools_column:
                st.caption("OUTILS INTÉGRÉS")
                for module_name in module_names:
                    st.button(
                        f"Ouvrir {module_name}",
                        key=(
                            f"engineering-open-{section_index}-"
                            f"{PAGE_NAMES.index(module_name)}"
                        ),
                        width="stretch",
                        on_click=set_current_page,
                        args=(module_name,),
                    )
    st.caption(
        "Toutes les valeurs de conception restent à confirmer par les analyses, "
        "données constructeur, études locales et codes applicables. Les saisies "
        "de l’application ne sont pas enregistrées dans un dossier projet partagé."
    )


def show_input_error(message: str) -> None:
    st.markdown(
        f'<div class="alluro-status red">Entrée à corriger : {message}</div>',
        unsafe_allow_html=True,
    )


def editor_records(edited: object) -> list[dict[str, object]]:
    if isinstance(edited, list) and all(isinstance(row, dict) for row in edited):
        return [dict(row) for row in edited]
    to_dict = getattr(edited, "to_dict", None)
    if callable(to_dict):
        records = to_dict("records")
        if isinstance(records, list) and all(
            isinstance(row, dict) for row in records
        ):
            return [dict(row) for row in records]
    raise TypeError("Le tableau éditable a retourné un format non reconnu.")


def render_report(
    *,
    key: str,
    title: str,
    rows: tuple[tuple[str, str, str, str], ...],
    notes: tuple[str, ...],
    chart_series: tuple[ChartSeries, ...] = (),
) -> None:
    pdf = build_pdf_report(
        title=title,
        rows=rows,
        notes=notes,
        chart_series=chart_series,
    )
    st.download_button(
        "Télécharger le rapport PDF",
        data=pdf,
        file_name=f"alluro-{key}.pdf",
        mime="application/pdf",
        key=f"download-{key}",
    )


def render_water_quality() -> None:
    st.header("Qualité de l’eau · bilan ionique & indices")
    show_demo_notice()

    default_ions = {
        "calcium": 60.0,
        "magnesium": 24.3,
        "sodium": 229.9,
        "potassium": 3.9,
        "barium": 0.0,
        "strontium": 0.0,
        "chloride": 354.5,
        "sulfate": 96.1,
        "bicarbonate": 189.0,
        "carbonate": 0.0,
        "nitrate": 0.0,
        "fluoride": 0.0,
    }
    left, right = st.columns(2)
    ions = {}
    cation_fields = [key for key, (_label, _mass, charge) in ION_DATA.items() if charge > 0]
    anion_fields = [key for key, (_label, _mass, charge) in ION_DATA.items() if charge < 0]
    with left:
        st.subheader("Cations · mg/L")
        for key in cation_fields:
            ions[key] = st.number_input(
                f"{ION_DATA[key][0]} · mg/L",
                min_value=0.0,
                value=default_ions[key],
                step=1.0,
                key=f"water-{key}",
            )
    with right:
        st.subheader("Anions · mg/L")
        for key in anion_fields:
            ions[key] = st.number_input(
                f"{ION_DATA[key][0]} · mg/L",
                min_value=0.0,
                value=default_ions[key],
                step=1.0,
                key=f"water-{key}",
            )

    try:
        balance = calculate_ion_balance(ions)
        first, second, third = st.columns(3)
        first.metric("Somme cations", f"{balance.cations_meq_l:.3f} meq/L")
        second.metric("Somme anions", f"{balance.anions_meq_l:.3f} meq/L")
        third.metric("Écart d’électroneutralité", f"{balance.error_percent:.2f} %")
        show_status(
            balance.status,
            "Équilibre dans la tolérance indicative"
            if balance.status == "green"
            else "Alerte · écart supérieur à 5 %"
            if balance.status == "orange"
            else "Écart supérieur à 10 % · analyse à vérifier",
        )
        st.caption(
            "meq/L = (mg/L × |charge|) / masse molaire (g/mol). "
            "Vigilance au-delà de 5 % ; seuil d’alerte renforcé à 10 %."
        )
        st.dataframe(
            [
                {
                    "Ion": ION_DATA[key][0],
                    "Concentration · mg/L": ions[key],
                    "Concentration · meq/L": balance.species_meq_l[key],
                }
                for key in ION_DATA
            ],
            hide_index=True,
            width="stretch",
        )
        ion_chart = go.Figure(
            go.Pie(
                labels=["Cations", "Anions"],
                values=[balance.cations_meq_l, balance.anions_meq_l],
                hole=0.58,
                sort=False,
                marker=dict(colors=["#045DCA", "#27D3EA"]),
                textinfo="label+percent",
                textposition="inside",
                hovertemplate="%{label}: %{value:.3f} meq/L<br>%{percent}<extra></extra>",
            )
        )
        ion_chart.update_layout(
            title="Répartition des charges · meq/L",
            annotations=[
                dict(
                    text=f"Écart<br>{balance.error_percent:.1f} %",
                    x=0.5,
                    y=0.5,
                    xref="paper",
                    yref="paper",
                    showarrow=False,
                    font=dict(size=14, color="#0A1F44"),
                )
            ],
        )
        render_plotly_chart(ion_chart)
        st.caption(
            "Le donut répartit les charges en valeur absolue; interpréter l’écart "
            "avec l’indicateur d’électroneutralité ci-dessus."
        )
    except (TypeError, ValueError) as exc:
        show_input_error(str(exc))
        balance = None

    st.divider()
    st.subheader("Indices de Langelier (LSI) et Ryznar (RSI)")
    chem_left, chem_right = st.columns(2)
    with chem_left:
        ph = st.number_input("pH", min_value=0.0, max_value=14.0, value=7.4, step=0.1)
        temperature_c = st.number_input(
            "Température · °C", min_value=-10.0, max_value=100.0, value=25.0, step=1.0
        )
        tds_mg_l = st.number_input(
            "TDS · mg/L", min_value=0.1, value=1000.0, step=50.0
        )
    with chem_right:
        calcium_hardness = st.number_input(
            "Dureté calcique · mg/L en CaCO₃",
            min_value=0.1,
            value=150.0,
            step=5.0,
        )
        alkalinity = st.number_input(
            "Alcalinité · mg/L en CaCO₃",
            min_value=0.1,
            value=155.0,
            step=5.0,
        )
    try:
        indices = calculate_scaling_indices(
            ph=ph,
            temperature_c=temperature_c,
            tds_mg_l=tds_mg_l,
            calcium_hardness_mg_l_as_caco3=calcium_hardness,
            alkalinity_mg_l_as_caco3=alkalinity,
        )
        lsi_col, rsi_col = st.columns(2)
        with lsi_col:
            st.metric("pH de saturation · pHs", f"{indices.saturation_ph:.2f}")
            st.metric("LSI = pH − pHs", f"{indices.lsi:+.2f}")
            show_status(indices.lsi_status, indices.lsi_diagnosis)
        with rsi_col:
            st.metric("RSI = 2 × pHs − pH", f"{indices.rsi:.2f}")
            show_status(indices.rsi_status, indices.rsi_diagnosis)
        st.caption(
            "Criblage empirique uniquement : la spéciation, les activités ioniques "
            "et les conditions de concentration dans les étages RO ne sont pas modélisées."
        )
    except (TypeError, ValueError) as exc:
        show_input_error(str(exc))
        indices = None

    if balance is not None and indices is not None:
        render_report(
            key="qualite-eau",
            title="Qualité de l’eau · bilan ionique et indices",
            rows=(
                ("Cations", f"{balance.cations_meq_l:.3f}", "meq/L", ""),
                ("Anions", f"{balance.anions_meq_l:.3f}", "meq/L", ""),
                ("Écart ionique", f"{balance.error_percent:.2f}", "%", balance.status),
                ("pH de saturation", f"{indices.saturation_ph:.2f}", "-", ""),
                ("Indice LSI", f"{indices.lsi:+.2f}", "-", indices.lsi_status),
                ("Indice RSI", f"{indices.rsi:.2f}", "-", indices.rsi_status),
            ),
            notes=(
                "Écart ionique calculé sur l’analyse saisie ; une alerte s’affiche au-delà de 5 %.",
                "LSI/RSI sont des indices de criblage. Confirmer la chimie, la température et la méthode avec le concepteur.",
                "Valeurs par défaut illustratives, à remplacer par une analyse de laboratoire validée.",
            ),
            chart_series=(
                ChartSeries(
                    "Charges · meq/L",
                    (balance.cations_meq_l, balance.anions_meq_l),
                    STATUS_COLORS[balance.status],
                ),
            ),
        )


def render_pretreatment() -> None:
    st.header("Prétraitement · Jar Test & floculation")
    show_demo_notice()
    col1, col2 = st.columns(2)
    with col1:
        flow = st.number_input("Débit d’eau brute · m³/h", min_value=0.1, value=50.0, step=5.0)
        tank_volume = st.number_input("Volume utile du bassin · m³", min_value=0.1, value=12.0)
        power = st.number_input("Puissance dissipée · W", min_value=0.0, value=180.0, step=10.0)
        viscosity = st.number_input(
            "Viscosité dynamique · Pa·s",
            min_value=0.000001,
            value=0.001002,
            format="%.6f",
        )
    with col2:
        st.markdown("**Doses à évaluer · mg/L**")
        doses = {
            "Coagulant": st.number_input("Coagulant · mg/L", min_value=0.0, value=25.0),
            "Floculant": st.number_input("Floculant · mg/L", min_value=0.0, value=0.5),
            "Antitartre": st.number_input("Antitartre · mg/L", min_value=0.0, value=3.0),
            "Bisulfite de sodium": st.number_input(
                "Bisulfite de sodium · mg/L", min_value=0.0, value=5.0
            ),
        }
    st.markdown("**Résultat mesuré du Jar Test (facultatif)**")
    turbidity_left, turbidity_right = st.columns(2)
    with turbidity_left:
        raw_turbidity = st.number_input(
            "Turbidité eau brute · NTU", min_value=0.0, value=12.0
        )
    with turbidity_right:
        treated_turbidity = st.number_input(
            "Turbidité après essai · NTU", min_value=0.0, value=1.2
        )

    try:
        result = calculate_pretreatment(
            flow_m3_h=flow,
            doses_mg_l=doses,
            tank_volume_m3=tank_volume,
            power_w=power,
            dynamic_viscosity_pa_s=viscosity,
            raw_turbidity_ntu=raw_turbidity,
            treated_turbidity_ntu=treated_turbidity,
        )
    except (TypeError, ValueError) as exc:
        show_input_error(str(exc))
        return

    one, two, three = st.columns(3)
    one.metric("Temps de séjour", f"{result.contact_time_min:.1f} min")
    two.metric("Gradient G", f"{result.velocity_gradient_s:.1f} s⁻¹")
    three.metric(
        "Abattement de turbidité mesuré",
        f"{result.turbidity_removal_percent:.1f} %",
    )
    st.caption("L’abattement affiché provient des turbidités saisies, pas d’une prédiction.")
    dose_names = list(result.reagent_doses_kg_h)
    render_plotly_chart(
        go.Figure(
            go.Bar(
                x=dose_names,
                y=[result.reagent_doses_kg_h[name] for name in dose_names],
                marker_color="#143746",
            )
        ).update_layout(
            title="Consommation calculée des réactifs",
            xaxis_title="Réactif",
            yaxis_title="kg/h",
            margin=dict(l=20, r=20, t=50, b=20),
        )
    )
    jar_chart = go.Figure(
        go.Pie(
            labels=["Turbidité éliminée", "Turbidité résiduelle"],
            values=[raw_turbidity - treated_turbidity, treated_turbidity],
            hole=0.58,
            sort=False,
            textinfo="percent",
            hovertemplate="%{label}: %{value:.2f} NTU (%{percent})<extra></extra>",
            marker=dict(
                colors=[STATUS_COLORS["green"], "#53646B"],
                line=dict(color="#FFFFFF", width=2),
            ),
        )
    )
    jar_chart.update_layout(
        title="Répartition de la turbidité mesurée",
        showlegend=True,
        annotations=[
            dict(
                text=f"<b>{raw_turbidity:.1f}</b><br>NTU brut",
                x=0.5,
                y=0.5,
                showarrow=False,
            )
        ],
    )
    render_plotly_chart(jar_chart)
    render_report(
        key="pretreatment",
        title="Prétraitement · Jar Test et floculation",
        rows=tuple(
            (f"Dose {name}", f"{dose:.3f}", "kg/h", "")
            for name, dose in result.reagent_doses_kg_h.items()
        )
        + (
            ("Temps de séjour", f"{result.contact_time_min:.2f}", "min", ""),
            ("Gradient de vitesse G", f"{result.velocity_gradient_s:.2f}", "s⁻¹", ""),
            (
                "Abattement mesuré",
                f"{result.turbidity_removal_percent:.1f}",
                "%",
                "",
            ),
        ),
        notes=(
            "Dose massique = dose (mg/L) × débit (m³/h) / 1 000.",
            "G = √(P / (μ × V)) en unités SI (P en W, μ en Pa·s, V en m³) ; vérifier le critère adapté au bassin et au procédé.",
            "Les doses et essais initiaux sont illustratifs. Optimiser par essais de laboratoire et exigences constructeur.",
        ),
        chart_series=(
            ChartSeries(
                "Turbidité · NTU",
                (raw_turbidity, treated_turbidity),
                STATUS_COLORS["green"],
            ),
        ),
    )


def render_energy() -> None:
    st.header("Bilan énergétique & OpEx")
    show_demo_notice()
    left, right = st.columns(2)
    with left:
        permeate_flow = st.number_input(
            "Débit de perméat · m³/h", min_value=0.1, value=50.0, step=5.0
        )
        recovery_percent = st.number_input(
            "Taux de récupération · %", min_value=1.0, max_value=99.0, value=45.0
        )
        pressure = st.number_input(
            "Pression de pompe HP · barg", min_value=0.1, value=60.0, step=1.0
        )
        booster_pressure = st.number_input(
            "Surpression booster · bar", min_value=0.0, value=0.0, step=0.5
        )
    with right:
        pump_eff = st.number_input(
            "Rendement pompe · %", min_value=1.0, max_value=100.0, value=82.0
        )
        motor_eff = st.number_input(
            "Rendement moteur · %", min_value=1.0, max_value=100.0, value=95.0
        )
        vfd_eff = st.number_input(
            "Rendement VFD · %", min_value=1.0, max_value=100.0, value=97.0
        )
        erd_eff = st.number_input(
            "Rendement hydraulique ERD / PX · %",
            min_value=0.0,
            max_value=100.0,
            value=95.0,
        )
        tariff = st.number_input(
            "Tarif électrique · DZD/kWh",
            min_value=0.0,
            value=float(convert_eur_to_dzd(Decimal("0.18"))),
            step=1.0,
        )
        st.caption(
            f"Tarif de démonstration converti avec le taux indicatif "
            f"1 EUR ≈ {EUR_TO_DZD_REFERENCE_RATE} DZD. Remplacez-le par le tarif local."
        )

    try:
        comparison = compare_energy_scenarios(
            permeate_flow_m3_h=permeate_flow,
            recovery_fraction=recovery_percent / 100,
            pump_pressure_bar=pressure,
            pump_efficiency=pump_eff / 100,
            motor_efficiency=motor_eff / 100,
            vfd_efficiency=vfd_eff / 100,
            electricity_tariff_dzd_per_kwh=tariff,
            erd_efficiency=erd_eff / 100,
            booster_pressure_bar=booster_pressure,
        )
    except (TypeError, ValueError) as exc:
        show_input_error(str(exc))
        return

    left, right = st.columns(2)
    for column, scenario in (
        (left, comparison.without_erd),
        (right, comparison.with_erd),
    ):
        with column:
            st.subheader(scenario.name)
            st.metric("Énergie spécifique · kWh/m³", f"{scenario.specific_energy_kwh_m3:.3f}")
            st.metric(
                "Coût énergétique · DZD/m³",
                f"{scenario.energy_cost_dzd_per_m3:,.2f}".replace(",", " "),
            )
    show_status(
        "green" if comparison.energy_saving_percent > 0 else "orange",
        f"Gain énergétique calculé avec ERD : {comparison.energy_saving_percent:.1f} %",
    )
    sec_without_erd = comparison.without_erd.specific_energy_kwh_m3
    sec_with_erd = comparison.with_erd.specific_energy_kwh_m3
    energy_difference = sec_without_erd - sec_with_erd
    if abs(energy_difference) < 1e-9:
        energy_labels = ["Énergie spécifique"]
        energy_values = [sec_without_erd]
        center_label = "SEC<br>kWh/m³"
    elif energy_difference > 0:
        energy_labels = ["SEC nette avec ERD", "Énergie évitée"]
        energy_values = [sec_with_erd, energy_difference]
        center_label = f"Sans ERD<br>{sec_without_erd:.2f} kWh/m³"
    else:
        energy_labels = ["SEC sans ERD", "Surconsommation avec ERD"]
        energy_values = [sec_without_erd, -energy_difference]
        center_label = f"Avec ERD<br>{sec_with_erd:.2f} kWh/m³"
    energy_chart = go.Figure(
        go.Pie(
            labels=energy_labels,
            values=energy_values,
            hole=0.58,
            sort=False,
            marker=dict(colors=["#079ADF", "#16A34A"]),
            textinfo="percent",
            hovertemplate="%{label}: %{value:.3f} kWh/m³<br>%{percent}<extra></extra>",
        )
    )
    energy_chart.update_layout(
        title="Répartition de l’énergie spécifique",
        annotations=[
            dict(
                text=center_label,
                x=0.5,
                y=0.5,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(size=13, color="#0A1F44"),
            )
        ],
    )
    render_plotly_chart(energy_chart)
    if energy_difference > 0:
        st.caption(
            "Le donut décompose la SEC de référence sans ERD entre consommation "
            "nette avec ERD et énergie évitée."
        )
    elif energy_difference < 0:
        st.caption(
            "Le donut décompose la SEC avec ERD entre la référence sans ERD et "
            "la surconsommation calculée dans ce scénario."
        )
    else:
        st.caption("Le modèle calcule ici des SEC identiques avec et sans ERD.")
    render_sonelgaz_tariff_simulation(comparison, permeate_flow)
    render_report(
        key="energie",
        title="Bilan énergétique · comparaison ERD",
        rows=(
            (
                "SEC sans ERD",
                f"{comparison.without_erd.specific_energy_kwh_m3:.3f}",
                "kWh/m³",
                "",
            ),
            (
                "Coût sans ERD",
                f"{comparison.without_erd.energy_cost_dzd_per_m3:,.2f}".replace(",", " "),
                "DZD/m³",
                "",
            ),
            (
                "SEC avec ERD / PX",
                f"{comparison.with_erd.specific_energy_kwh_m3:.3f}",
                "kWh/m³",
                "",
            ),
            (
                "Coût avec ERD",
                f"{comparison.with_erd.energy_cost_dzd_per_m3:,.2f}".replace(",", " "),
                "DZD/m³",
                "",
            ),
            ("Gain énergétique estimé", f"{comparison.energy_saving_percent:.1f}", "%", "green"),
        ),
        notes=(
            "Le modèle compare la pression hydraulique fournie et la récupération sur le débit de concentrat, puis applique les rendements pompe, moteur et variateur.",
            "Le calcul ne couvre que la pompe HP et un ERD hydraulique idéalement modélisé. Il ne remplace ni une courbe constructeur ni un bilan énergétique complet.",
            "Pression de pompe, rendements et tarif sont des valeurs de démonstration modifiables. Le tarif initial est converti au taux indicatif fourni; confirmer le tarif local en DZD.",
        ),
        chart_series=(
            ChartSeries(
                "SEC · kWh/m³",
                (
                    comparison.without_erd.specific_energy_kwh_m3,
                    comparison.with_erd.specific_energy_kwh_m3,
                ),
                STATUS_COLORS["green"],
            ),
        ),
    )


def render_risks() -> None:
    st.header("Risques")
    show_demo_notice()
    defaults = [
        {
            "Risque": "Retard livraison pompe HP",
            "Probabilité (1-5)": 4,
            "Impact (1-5)": 4,
            "Prévention / réduction": "Jalons contractuels, revue des documents et suivi fabrication/FAT avec le fournisseur.",
            "Réponse si déclenchement": "Escalader le retard, étudier un transport accéléré ou une solution de secours après validation technique.",
            "Indicateur de suivi": "Date ferme de livraison, avancement fabrication, statut FAT et marge planning.",
        },
        {
            "Risque": "SDI15 eau brute hors cible",
            "Probabilité (1-5)": 3,
            "Impact (1-5)": 4,
            "Prévention / réduction": "Caractériser les variations saisonnières de SDI₁₅, turbidité et TSS; confirmer le prétraitement par essais.",
            "Réponse si déclenchement": "Appliquer les consignes d’exploitation validées, ajuster le prétraitement et consulter les exigences du fournisseur de membranes.",
            "Indicateur de suivi": "Tendance SDI₁₅, turbidité/TSS, pertes de charge et fréquence des nettoyages.",
        },
        {
            "Risque": "Blooms / méduses ou débris à la prise d’eau",
            "Probabilité (1-5)": 3,
            "Impact (1-5)": 4,
            "Prévention / réduction": "Suivre la qualité de la ressource et la saisonnalité; maintenir les grilles accessibles et leur nettoyage planifié.",
            "Réponse si déclenchement": "Activer la procédure approuvée de protection/nettoyage de la prise; réduire ou arrêter le captage selon les consignes d’exploitation.",
            "Indicateur de suivi": "Perte de charge des grilles, débit de prise et fréquence des nettoyages.",
        },
        {
            "Risque": "Cyclone / surcote affectant prise et rejet",
            "Probabilité (1-5)": 2,
            "Impact (1-5)": 5,
            "Prévention / réduction": "Vérifier les niveaux de projet, protections et ancrages avec les données locales et les critères de conception applicables.",
            "Réponse si déclenchement": "Appliquer le plan d’alerte et de mise en sécurité du site; inspecter prise, rejet et équipements avant remise en service.",
            "Indicateur de suivi": "Alertes météo officielles, niveaux d’eau, inspections et disponibilité des équipements critiques.",
        },
        {
            "Risque": "Exposition aux produits chimiques",
            "Probabilité (1-5)": 2,
            "Impact (1-5)": 5,
            "Prévention / réduction": "EPI adaptés, FDS accessibles, rétentions inspectées et formation aux procédures de manutention.",
            "Réponse si déclenchement": "Isoler la zone et appliquer la procédure d’urgence/FDS; alerter les responsables et ne reprendre qu’après sécurisation.",
            "Indicateur de suivi": "Inspections des rétentions, écarts signalés et incidents/presqu’accidents.",
        },
        {
            "Risque": "Dérive du budget énergie",
            "Probabilité (1-5)": 3,
            "Impact (1-5)": 3,
            "Prévention / réduction": "Établir une référence de consommation spécifique et suivre les rendements des principaux équipements.",
            "Réponse si déclenchement": "Analyser les causes (débit, pression, rendement, tarif) et valider les actions d’optimisation avant mise en œuvre.",
            "Indicateur de suivi": "kWh/m³, coût unitaire, débit produit et rendements pompe/ERD.",
        },
    ]
    edited = st.data_editor(
        defaults,
        num_rows="dynamic",
        width="stretch",
        column_config={
            "Risque": st.column_config.TextColumn("Risque", required=True),
            "Probabilité (1-5)": st.column_config.NumberColumn(
                "Probabilité (1-5)", min_value=1, max_value=5, step=1, required=True
            ),
            "Impact (1-5)": st.column_config.NumberColumn(
                "Impact (1-5)", min_value=1, max_value=5, step=1, required=True
            ),
            "Prévention / réduction": st.column_config.TextColumn(
                "Prévention / réduction", required=True
            ),
            "Réponse si déclenchement": st.column_config.TextColumn(
                "Réponse si déclenchement", required=True
            ),
            "Indicateur de suivi": st.column_config.TextColumn(
                "Indicateur de suivi", required=True
            ),
        },
        key="risk-register",
    )
    st.caption(
        "Pistes inspirées des enjeux décrits dans le rapport fourni sur le site "
        "Perur/Nemmeli (campagne 2013) : qualité variable de l’eau, TSS, blooms/"
        "méduses, prise/rejet et aléas côtiers. Ce cas historique n’est pas une "
        "norme ni une analyse de votre site; adapter les réponses aux études locales."
    )
    try:
        risk_rows = editor_records(edited)
        assessments = [
            calculate_risk_score(
                row["Probabilité (1-5)"],
                row["Impact (1-5)"],
            )
            for row in risk_rows
        ]
    except (KeyError, TypeError, ValueError) as exc:
        show_input_error(str(exc))
        return

    if assessments:
        heat = go.Figure(
            data=go.Heatmap(
                z=[[probability * impact for impact in range(1, 6)] for probability in range(1, 6)],
                x=[1, 2, 3, 4, 5],
                y=[1, 2, 3, 4, 5],
                zmin=1,
                zmax=25,
                colorscale=[
                    [0.0, STATUS_COLORS["green"]],
                    [3 / 24, STATUS_COLORS["green"]],
                    [4 / 24, STATUS_COLORS["orange"]],
                    [11 / 24, STATUS_COLORS["orange"]],
                    [12 / 24, STATUS_COLORS["red"]],
                    [1.0, STATUS_COLORS["red"]],
                ],
                colorbar=dict(title="P × I"),
                hovertemplate="Probabilité %{y}<br>Impact %{x}<br>Score %{z}<extra></extra>",
            )
        )
        for index, (row, assessment) in enumerate(zip(risk_rows, assessments)):
            heat.add_trace(
                go.Scatter(
                    x=[assessment.impact],
                    y=[assessment.probability],
                    mode="markers+text",
                    text=[str(index + 1)],
                    textposition="middle center",
                    marker=dict(size=26, color="white", line=dict(color="#143746", width=2)),
                    name=str(row["Risque"]),
                    hovertemplate=(
                        f"{row['Risque']}<br>P×I = {assessment.score}"
                        "<extra></extra>"
                    ),
                    showlegend=False,
                )
            )
        heat.update_layout(
            title="Matrice P × I · score de 1 à 25",
            xaxis_title="Impact",
            yaxis_title="Probabilité",
            yaxis=dict(autorange="reversed", dtick=1),
            xaxis=dict(dtick=1),
        )
        render_plotly_chart(heat)

    st.markdown("**Indicateurs HSE & qualité eau brute**")
    one, two, three = st.columns(3)
    with one:
        hours = st.number_input(
            "Heures sans accident avec arrêt · h", min_value=0, value=1200, step=100
        )
        st.metric("Heures sans accident", f"{hours:,} h".replace(",", " "))
    with two:
        near_misses = st.number_input(
            "Presqu’accidents déclarés · nombre", min_value=0, value=2, step=1
        )
        st.metric("Presqu’accidents déclarés", f"{near_misses}")
    with three:
        sdi = st.number_input("SDI₁₅ eau brute", min_value=0.0, value=2.5, step=0.1)
        sdi_status = assess_sdi15(sdi)
        st.metric("SDI₁₅", f"{sdi:.1f}")
        show_status(sdi_status.status, sdi_status.description)
    st.caption(
        "Bandes de risques illustratives : 1–4 vert, 5–12 orange, 13–25 rouge. "
        "Adapter l’échelle au registre et aux critères HSE du projet. Seuil SDI₁₅ indicatif."
    )
    risk_report_rows = tuple(
        item
        for row, assessment in zip(risk_rows, assessments)
        for item in (
            (
                str(row["Risque"]),
                f"{assessment.score} (P{assessment.probability} × I{assessment.impact})",
                "score",
                assessment.status,
            ),
            (
                f"Prévention · {row['Risque']}",
                str(row["Prévention / réduction"]),
                "action",
                "",
            ),
            (
                f"Réponse · {row['Risque']}",
                str(row["Réponse si déclenchement"]),
                "action",
                "",
            ),
            (
                f"Suivi · {row['Risque']}",
                str(row["Indicateur de suivi"]),
                "indicateur",
                "",
            ),
        )
    )
    report_rows = risk_report_rows + (
        ("Heures sans accident", f"{hours}", "h", ""),
        ("Presqu’accidents", f"{near_misses}", "nombre", ""),
        ("SDI₁₅ eau brute", f"{sdi:.1f}", "-", sdi_status.status),
    )
    chart = ChartSeries(
        "Scores P×I",
        (
            tuple(float(item.score) for item in assessments)
            if len(assessments) > 1
            else (float(assessments[0].score), float(assessments[0].score))
            if assessments
            else (0.0, 1.0)
        ),
        STATUS_COLORS["orange"],
    )
    render_report(
        key="risques",
        title="Registre des risques",
        rows=report_rows,
        notes=(
            "Score de criblage = probabilité × impact ; niveaux affichés comme bandes indicatives.",
            "Les actions et indicateurs sont des pistes à adapter au site; elles ne constituent pas une analyse de risque approuvée.",
            "Le rapport Perur/Nemmeli fourni décrit un cas spécifique et des données historiques; ses constats ne sont pas des critères universels.",
            "Heures sans accident et presqu’accidents sont des données saisies, non vérifiées par l’application.",
            "Le seuil SDI₁₅ doit être confirmé selon la source, le prétraitement et les exigences membranes.",
        ),
        chart_series=(chart,),
    )


def render_project_evm() -> None:
    st.header("Pilotage EVM")
    dashboard_tab, scenario_tab = st.tabs(
        ["Indicateurs de pilotage", "Scénario What-if"]
    )
    with dashboard_tab:
        render_evm_dashboard()
    with scenario_tab:
        render_evm()


def render_procurement() -> None:
    st.header("Approvisionnements · FAT / SAT")
    show_demo_notice()
    defaults = [
        {
            "Équipement": "Membranes RO",
            "Commande": "En attente",
            "Livraison": "En attente",
            "FAT": "N/A",
            "SAT": "En attente",
            "Responsable / note": "Fiche technique à approuver",
        },
        {
            "Équipement": "Pompe haute pression",
            "Commande": "En attente",
            "Livraison": "En attente",
            "FAT": "À planifier",
            "SAT": "En attente",
            "Responsable / note": "Courbe et NPSH à confirmer",
        },
        {
            "Équipement": "Tubes sous pression",
            "Commande": "En attente",
            "Livraison": "En attente",
            "FAT": "À planifier",
            "SAT": "En attente",
            "Responsable / note": "Pression de calcul à vérifier",
        },
        {
            "Équipement": "Variateurs de fréquence",
            "Commande": "En attente",
            "Livraison": "En attente",
            "FAT": "À planifier",
            "SAT": "En attente",
            "Responsable / note": "Essais E/S et protections",
        },
    ]
    statuses = ["En attente", "En cours", "Terminé", "Bloqué", "À planifier", "N/A"]
    edited = st.data_editor(
        defaults,
        num_rows="dynamic",
        width="stretch",
        column_config={
            name: st.column_config.SelectboxColumn(name, options=statuses)
            for name in ("Commande", "Livraison", "FAT", "SAT")
        },
        key="procurement-tracker",
    )
    try:
        records = editor_records(edited)
    except TypeError as exc:
        show_input_error(str(exc))
        return
    stage_names = ("Commande", "Livraison", "FAT", "SAT")
    complete = [
        sum(record.get(stage) == "Terminé" for record in records)
        for stage in stage_names
    ]
    render_plotly_chart(
        go.Figure(
            go.Bar(
                x=stage_names,
                y=complete,
                marker_color="#143746",
            )
        ).update_layout(
            title="Équipements dont le jalon est terminé",
            yaxis_title="Nombre d’équipements",
            margin=dict(l=20, r=20, t=50, b=20),
        )
    )
    report_rows = tuple(
        (
            f"{record.get('Équipement', 'Équipement')} · {stage}",
            str(record.get(stage, "En attente")),
            "état",
            "green"
            if record.get(stage) == "Terminé"
            else "red"
            if record.get(stage) == "Bloqué"
            else "orange",
        )
        for record in records
        for stage in stage_names
    )
    render_report(
        key="approvisionnements",
        title="Suivi des approvisionnements et essais FAT/SAT",
        rows=report_rows or (("Aucun équipement", "—", "—", ""),),
        notes=(
            "Registre de suivi local au navigateur ; aucune donnée n’est persistée dans une base par cette application.",
            "Définir les critères d’acceptation FAT/SAT, responsables, dates requises et preuves contractuelles par équipement.",
        ),
        chart_series=(
            ChartSeries(
                "Jalons terminés",
                tuple(float(value) for value in complete) if complete else (0.0, 0.0),
            ),
        ),
    )


def render_evm() -> None:
    st.header("Simulateur EVM · What-if")
    show_demo_notice()
    st.caption(
        f"Tous les montants sont en {COST_CURRENCY}. Les valeurs de démonstration "
        f"sont converties au taux indicatif 1 EUR ≈ {EUR_TO_DZD_REFERENCE_RATE} DZD."
    )
    unit = COST_CURRENCY
    monetary_step = float(convert_eur_to_dzd(Decimal("10000")))
    overrun_max = int(convert_eur_to_dzd(Decimal("500000")))
    overrun_default = int(convert_eur_to_dzd(Decimal("50000")))
    overrun_step = int(convert_eur_to_dzd(Decimal("5000")))
    top_left, top_right = st.columns(2)
    with top_left:
        pv = st.number_input(
            "PV · Planned Value · DZD",
            min_value=1.0,
            value=float(convert_eur_to_dzd(Decimal("500000"))),
            step=monetary_step,
        )
        ev = st.number_input(
            "EV · Earned Value · DZD",
            min_value=0.0,
            value=float(convert_eur_to_dzd(Decimal("450000"))),
            step=monetary_step,
        )
        ac = st.number_input(
            "AC · Actual Cost · DZD",
            min_value=1.0,
            value=float(convert_eur_to_dzd(Decimal("520000"))),
            step=monetary_step,
        )
        bac = st.number_input(
            "BAC · Budget at Completion · DZD",
            min_value=1.0,
            value=float(convert_eur_to_dzd(Decimal("1000000"))),
            step=monetary_step,
        )
    with top_right:
        start = st.date_input("Date de début de référence", value=date.today())
        duration = st.number_input(
            "Durée de référence · jours calendaires",
            min_value=1,
            max_value=3650,
            value=365,
            step=7,
        )
        delay = st.slider("Retard approvisionnement simulé · jours", 0, 120, 14)
        overrun = st.slider(
            f"Surcoût simulé · {COST_CURRENCY}",
            min_value=0,
            max_value=overrun_max,
            value=overrun_default,
            step=overrun_step,
        )
    try:
        scenario = simulate_evm(
            planned_value=pv,
            earned_value=ev,
            actual_cost=ac,
            budget_at_completion=bac,
            delay_days=delay,
            overrun_cost=float(overrun),
            project_start=start,
            baseline_duration_days=int(duration),
        )
    except (TypeError, ValueError) as exc:
        show_input_error(str(exc))
        return

    spi_status = "green" if scenario.spi >= 1 else "orange" if scenario.spi >= 0.9 else "red"
    cpi_status = "green" if scenario.cpi >= 1 else "orange" if scenario.cpi >= 0.9 else "red"
    first, second, third, fourth = st.columns(4)
    with first:
        st.metric("SPI simulé", f"{scenario.spi:.3f}")
        show_status(spi_status)
    with second:
        st.metric("CPI simulé", f"{scenario.cpi:.3f}")
        show_status(cpi_status)
    with third:
        st.metric(
            "EAC · Estimate at Completion",
            f"{scenario.eac:,.0f} {unit}".replace(",", " ")
            if scenario.eac is not None
            else "Non calculable (EV = 0)",
        )
        show_status(cpi_status)
    with fourth:
        st.metric(
            "Fin projetée",
            scenario.projected_finish.strftime("%d/%m/%Y")
            if scenario.projected_finish
            else "Non calculable (SPI = 0)",
        )
        show_status(spi_status)
    st.caption(
        "Hypothèses : PV augmente au rythme BAC/durée pendant le retard, l’EV est "
        "figée pendant ce retard, puis le reste à faire suit le SPI simulé. "
        "Courbes de projection simplifiées, distinctes d’un planning P6 calculé."
    )
    dates = [point.day for point in scenario.points]
    figure = go.Figure()
    for name, values, color in (
        ("PV · référence", [point.planned_value for point in scenario.points], "#143746"),
        ("EV · acquis", [point.earned_value for point in scenario.points], STATUS_COLORS["green"]),
        ("AC · coûts / EAC projeté · DZD", [point.actual_cost for point in scenario.points], STATUS_COLORS["orange"]),
    ):
        figure.add_trace(go.Scatter(x=dates, y=values, mode="lines", name=name, line=dict(color=color)))
    figure.update_layout(
        title=f"Courbes EVM · scénario retard {delay} j / surcoût {overrun:,} {unit}".replace(",", " "),
        xaxis_title="Date",
        yaxis_title=unit,
        hovermode="x unified",
    )
    render_plotly_chart(figure)
    render_report(
        key="evm-what-if",
        title="Pilotage EVM · scénario What-if",
        rows=(
            ("PV initial", f"{pv:,.0f}".replace(",", " "), unit, ""),
            ("EV", f"{ev:,.0f}".replace(",", " "), unit, ""),
            ("AC initial", f"{ac:,.0f}".replace(",", " "), unit, ""),
            ("SPI simulé", f"{scenario.spi:.3f}", "-", spi_status),
            ("CPI simulé", f"{scenario.cpi:.3f}", "-", cpi_status),
            (
                "EAC",
                f"{scenario.eac:,.0f}".replace(",", " ") if scenario.eac is not None else "Non calculable",
                unit,
                cpi_status,
            ),
            ("Retard approvisionnement", f"{delay}", "jours", ""),
            ("Surcoût", f"{overrun:,.0f}".replace(",", " "), unit, ""),
            (
                "Fin projetée",
                scenario.projected_finish.strftime("%d/%m/%Y")
                if scenario.projected_finish
                else "Non calculable",
                "date",
                spi_status,
            ),
        ),
        notes=(
            "SPI = EV / PV simulé ; CPI = EV / (AC + surcoût) ; EAC = BAC / CPI.",
            "La date projetée repose sur une extrapolation du reste à faire ; elle ne recalcule ni chemin critique ni calendriers P6.",
            "Les entrées et résultats monétaires sont en DZD; la date d’état doit être cohérente.",
        ),
        chart_series=(
            ChartSeries(
                "PV",
                tuple(point.planned_value for point in scenario.points),
                "#143746",
            ),
            ChartSeries(
                "EV",
                tuple(point.earned_value for point in scenario.points),
                STATUS_COLORS["green"],
            ),
            ChartSeries(
                "AC / EAC",
                tuple(point.actual_cost for point in scenario.points),
                STATUS_COLORS["orange"],
            ),
        ),
    )


def render_hydraulics() -> None:
    st.header("Calculateur hydraulique · pertes de charge & DN/PN")
    show_demo_notice()
    left, right = st.columns(2)
    with left:
        flow = st.number_input("Débit · m³/h", min_value=0.01, value=50.0, step=5.0)
        length = st.number_input("Longueur droite · m", min_value=0.0, value=100.0, step=10.0)
        diameter = st.number_input(
            "Diamètre intérieur de calcul · m",
            min_value=0.001,
            value=0.300,
            format="%.3f",
        )
        roughness_mm = st.number_input(
            "Rugosité absolue · mm", min_value=0.0, value=0.045, format="%.3f"
        )
        minor_k = st.number_input(
            "Somme des coefficients singuliers K · -",
            min_value=0.0,
            value=5.0,
            step=0.5,
        )
    with right:
        hazen_c = st.number_input("Coefficient Hazen–Williams C · -", min_value=1.0, value=140.0)
        design_pressure = st.number_input(
            "Pression de calcul (incl. transitoires) · bar",
            min_value=0.0,
            value=12.0,
            step=1.0,
        )
        max_velocity = st.number_input(
            "Vitesse admissible de présélection · m/s",
            min_value=0.1,
            value=2.0,
            step=0.1,
        )
        viscosity = st.number_input(
            "Viscosité cinématique · m²/s",
            min_value=0.0000001,
            value=0.000001004,
            format="%.9f",
        )
    try:
        result = calculate_pipe_losses(
            flow_m3_h=flow,
            length_m=length,
            internal_diameter_m=diameter,
            roughness_m=roughness_mm / 1000,
            minor_loss_coefficient=minor_k,
            hazen_williams_c=hazen_c,
            design_pressure_bar=design_pressure,
            max_velocity_m_s=max_velocity,
            kinematic_viscosity_m2_s=viscosity,
        )
    except (TypeError, ValueError) as exc:
        show_input_error(str(exc))
        return

    one, two, three = st.columns(3)
    one.metric("Vitesse conduite saisie", f"{result.velocity_m_s:.2f} m/s")
    two.metric("Perte Darcy totale", f"{result.total_loss_m:.2f} mCE · {result.total_loss_bar:.3f} bar")
    three.metric("Perte Hazen–Williams", f"{result.hazen_williams_loss_m:.2f} mCE")
    dn_status = "green" if result.velocity_within_limit else "red"
    pn_status = "green" if result.pressure_within_range else "red"
    dn_col, pn_col = st.columns(2)
    with dn_col:
        st.metric("DN indicatif minimal", f"DN {result.recommended_dn_mm}")
        show_status(
            dn_status,
            "Vitesse dans la limite saisie"
            if result.velocity_within_limit
            else "Vitesse au-dessus de la limite · diamètre supérieur requis",
        )
    with pn_col:
        st.metric(
            "PN indicatif",
            f"PN {result.recommended_pn_bar}"
            if result.recommended_pn_bar is not None
            else "Au-delà de la gamme affichée",
        )
        show_status(
            pn_status,
            "Pression couverte par la gamme indicative"
            if result.pressure_within_range
            else "Pression supérieure à PN 40 · vérification spécifique requise",
        )
    st.caption(
        f"Reynolds : {result.reynolds_number:,.0f} · facteur de Darcy–Weisbach : "
        f"{result.darcy_friction_factor:.4f}. "
        "PN et DN sont des présélections, non des désignations dimensionnelles garanties."
    )
    losses = go.Figure(
        go.Bar(
            x=["Darcy linéaire", "Darcy singulière", "Hazen–Williams total"],
            y=[
                result.linear_loss_m,
                result.minor_loss_m,
                result.hazen_williams_loss_m,
            ],
            marker_color=["#143746", "#53646B", STATUS_COLORS["orange"]],
        )
    )
    losses.update_layout(title="Pertes de charge · mCE", yaxis_title="mCE", showlegend=False)
    render_plotly_chart(losses)
    render_report(
        key="hydraulique",
        title="Calcul hydraulique · pertes et DN/PN",
        rows=(
            ("Vitesse", f"{result.velocity_m_s:.3f}", "m/s", dn_status),
            ("Nombre de Reynolds", f"{result.reynolds_number:.0f}", "-", ""),
            ("Perte Darcy linéaire", f"{result.linear_loss_m:.3f}", "mCE", ""),
            ("Perte singulière", f"{result.minor_loss_m:.3f}", "mCE", ""),
            ("Perte Darcy totale", f"{result.total_loss_m:.3f}", "mCE", ""),
            ("Perte Darcy totale", f"{result.total_loss_bar:.4f}", "bar", ""),
            ("Perte Hazen–Williams", f"{result.hazen_williams_loss_m:.3f}", "mCE", ""),
            ("Diamètre nominal indicatif", f"DN {result.recommended_dn_mm}", "-", dn_status),
            (
                "Classe de pression indicative",
                f"PN {result.recommended_pn_bar}"
                if result.recommended_pn_bar is not None
                else "Au-delà de PN 40",
                "bar",
                pn_status,
            ),
        ),
        notes=(
            "Darcy–Weisbach utilise un facteur de frottement explicite (laminaire : 64/Re ; turbulent : approximation de Swamee–Jain).",
            "Hazen–Williams est une estimation empirique pour l’eau ; comparer les méthodes sur le périmètre choisi.",
            "Les DN/PN proposés proviennent de listes simplifiées. Vérifier diamètre intérieur réel, matériau, température, coups de bélier et référentiel applicable.",
        ),
        chart_series=(
            ChartSeries(
                "Pertes · mCE",
                (
                    result.linear_loss_m,
                    result.minor_loss_m,
                    result.hazen_williams_loss_m,
                ),
                "#143746",
            ),
        ),
    )


page = st.session_state.get("module_navigation", "Accueil")
if page == "What-if EVM":
    page = "Pilotage EVM"
if page not in PAGE_NAMES:
    page = "Accueil"
with st.sidebar.container(key="alluro-sidebar-brand"):
    mark_column, name_column = st.columns([1, 4], vertical_alignment="center")
    with mark_column:
        st.image(str(ALLURO_SYMBOL_PATH), width=42, alt="Symbole Alluro")
    with name_column:
        st.markdown(
            '<div class="alluro-brand-name">ALLURO'
            '<span class="alluro-brand-subtitle">HYDRAULICS ENGINEERING</span></div>',
            unsafe_allow_html=True,
        )
for group, page_group in NAV_GROUPS:
    st.sidebar.markdown(
        f'<div class="alluro-nav-group">{group}</div>',
        unsafe_allow_html=True,
    )
    for page_index, item in enumerate(page_group):
        st.sidebar.button(
            item,
            key=f"sidebar-nav-{PAGE_NAMES.index(item)}",
            type="primary" if page == item else "secondary",
            width="stretch",
            on_click=set_current_page,
            args=(item,),
        )
st.sidebar.divider()
st.sidebar.markdown(
    '<div class="alluro-side-footer">OUTILS DE PRÉSÉLECTION<br>'
    "Vérifier les données, hypothèses et limites constructeur avant toute "
    "décision de conception ou d’achat.</div>",
    unsafe_allow_html=True,
)
page_group_label = next(
    group for group, page_group in NAV_GROUPS if page in page_group
)
with st.container(
    key="alluro-app-header",
    horizontal=True,
    horizontal_alignment="distribute",
    vertical_alignment="center",
    wrap=True,
):
    st.image(
        str(ALLURO_WORDMARK_PATH),
        width=194,
        link="/",
        alt="Alluro Hydraulics Engineering",
    )
    st.markdown(
        f'<div class="alluro-appbar-context">{page_group_label} / {page}</div>',
        unsafe_allow_html=True,
    )
    st.button(
        "Fermer Ask IA" if st.session_state.get("alluro_ai_open", False) else "Ask IA",
        key="alluro-ai-toggle",
        type="primary"
        if st.session_state.get("alluro_ai_open", False)
        else "secondary",
        width="content",
        on_click=toggle_ai_assistant,
    )
if st.session_state.get("alluro_ai_open", False):
    render_ai_assistant(page)
if page == "Accueil":
    render_home(PAGE_NAMES)
elif page == "Engineering":
    render_engineering()
elif page == "Osmose inverse":
    render_osmosis()
elif page == "Simulateur d’ouvrage":
    render_simulation_3d()
elif page == "Planning P6":
    render_p6_schedule()
elif page == "Calculateur RO":
    render_ro_calculator()
elif page == "Pilotage EVM":
    render_project_evm()
elif page == "Qualité de l’eau":
    render_water_quality()
elif page == "Prétraitement · Jar Test":
    render_pretreatment()
elif page == "Énergie & OpEx":
    render_energy()
elif page == "Risques":
    render_risks()
elif page == "Approvisionnements FAT/SAT":
    render_procurement()
elif page == "Taux de change":
    render_currency_converter()
elif page == "Méthodologie & limites":
    render_methodology()
else:
    render_hydraulics()
