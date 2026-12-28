"""Streamlit replacements for the existing RO, planning, EVM, and guidance pages."""

from datetime import date
from decimal import Decimal
from html import escape
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from modules.currency import (
    COST_CURRENCY,
    EUR_TO_DZD_REFERENCE_RATE,
    convert_eur_to_dzd,
)
from modules.pdf_export import ChartSeries, build_pdf_report
from streamlit_pages.charting import render_plotly_chart
from pages.evm import calculate_evm
from ro_calculator.calculations import ROCalculationInputs, calculate_screening
from ro_planning.roles import ResourceRole
from ro_planning.schedule import compile_schedule
from ro_planning.schemas import (
    ResourceAssignment,
    ScheduleActivity,
    ScheduleProposal,
)
from ro_planning.xer_export import XER_TARGET_VERSION, XerExportError, build_xer_bytes


NAVY = "#143746"
MUTED = "#53646B"
STATIC_IMAGE_DIR = Path(__file__).resolve().parent.parent / "static" / "img"


def _navigate_to(page: str) -> None:
    st.session_state["module_navigation"] = page


def _navigation_button(label: str, destination: str, key: str) -> None:
    st.button(
        label,
        key=key,
        width="stretch",
        on_click=_navigate_to,
        args=(destination,),
    )


def _show_status(status: str) -> None:
    labels = {
        "green": "Vert · conforme / normal",
        "orange": "Orange · vigilance / limite",
        "red": "Rouge · risque / dépassement",
    }
    st.markdown(
        f'<span class="alluro-status {status}">{labels[status]}</span>',
        unsafe_allow_html=True,
    )


def _show_demo_notice() -> None:
    st.markdown(
        '<div class="alluro-note"><strong>Démonstration indicative.</strong> '
        "Les valeurs initiales sont modifiables et ne constituent pas des données de site.</div>",
        unsafe_allow_html=True,
    )


def _show_input_error(message: str) -> None:
    st.markdown(
        f'<span class="alluro-status red">Entrées à vérifier : {escape(message)}</span>',
        unsafe_allow_html=True,
    )


def render_home(page_names: tuple[str, ...]) -> None:
    st.markdown(
        """
        <section class="alluro-home-hero">
          <div>
            <div class="alluro-hero-kicker">ALLURO · WATER & EPC ENGINEERING</div>
            <h1>De l’analyse de l’eau<br>à la maîtrise du projet.</h1>
            <p>Un espace d’ingénierie pour caractériser, dimensionner et piloter les projets de traitement d’eau.</p>
          </div>
          <div class="alluro-hero-workflow" aria-label="Étapes d’ingénierie">
            <div class="alluro-hero-workflow-title">PARCOURS D’INGÉNIERIE</div>
            <div class="alluro-workflow-step"><span>01</span>Caractériser la ressource</div>
            <div class="alluro-workflow-line"></div>
            <div class="alluro-workflow-step"><span>02</span>Concevoir le procédé</div>
            <div class="alluro-workflow-line"></div>
            <div class="alluro-workflow-step"><span>03</span>Maîtriser l’exécution</div>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="alluro-home-intro">Les outils regroupent les calculs RO, '
        "l’hydraulique et le pilotage EPC dans une navigation commune.</p>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="alluro-note"><strong>Un seul espace de navigation.</strong> '
        "Les données ne sont pas encore enregistrées dans un dossier projet partagé ; "
        "les saisies restent dans la session en cours.</div>",
        unsafe_allow_html=True,
    )
    image_column, context_column = st.columns([1.6, 1], vertical_alignment="center")
    with image_column:
        st.image(
            str(STATIC_IMAGE_DIR / "desalination-plant-illustrative.jpeg"),
            width="stretch",
            alt="Vue illustrative d’une installation de dessalement en bord de mer",
        )
        st.caption(
            "Visuel fourni à titre illustratif ; il ne représente pas nécessairement "
            "un site réalisé par Alluro."
        )
    with context_column:
        st.markdown("### Une chaîne d’ingénierie intégrée")
        st.write(
            "Reliez les hypothèses de procédé, les calculs hydrauliques, les "
            "scénarios énergétiques et le pilotage EPC dans un même espace."
        )
        st.caption(
            "Les résultats restent des estimations tant que les données de site "
            "et les validations fabricant ne sont pas intégrées."
        )

    metric_columns = st.columns(3)
    metric_columns[0].metric("Modules réunis", f"{len(page_names) - 1}")
    metric_columns[1].metric("Exports disponibles", "PDF · XER")
    metric_columns[2].metric("Dossier projet partagé", "Non activé")

    action_columns = st.columns([1, 1, 3])
    with action_columns[0]:
        st.button(
            "Ouvrir le calculateur RO",
            key="home-primary-ro",
            type="primary",
            width="stretch",
            on_click=_navigate_to,
            args=("Calculateur RO",),
        )
    with action_columns[1]:
        _navigation_button("Préparer un planning P6", "Planning P6", "home-primary-p6")

    groups = (
        (
            "Études & procédé",
            (
                ("Osmose inverse", "Procédé et étapes d’une filière RO."),
                ("Calculateur RO", "Bilans de débit, membranes et pompe HP."),
                ("Qualité de l’eau", "Balance ionique et indices LSI/RSI."),
                ("Prétraitement · Jar Test", "Doses, G, temps de séjour et essais."),
                ("Énergie & OpEx", "Comparaison de scénarios avec/sans ERD."),
                ("Simulation 3D", "Schéma pédagogique interactif des flux."),
                ("Calculateur hydraulique", "Pertes de charge et présélection DN/PN."),
            ),
        ),
        (
            "Projet, risques & livrables",
            (
                ("Planning P6", "Planning générique et export XER."),
                ("Pilotage EVM", "SPI, CPI, écarts et seuils de projet."),
                ("What-if EVM", "Impact simulé des retards et surcoûts."),
                ("Risques & HSE", "Matrice P×I, registre HSE et SDI₁₅."),
                ("Approvisionnements FAT/SAT", "Suivi des jalons d’équipements."),
            ),
        ),
        (
            "Références & données",
            (
                ("Taux de change", "Convertisseur USD/EUR/DZD et historique Frankfurter."),
                ("Méthodologie & limites", "Équations, hypothèses et périmètre."),
            ),
        ),
    )
    page_names_set = set(page_names)
    for group_index, (group_title, cards) in enumerate(groups):
        st.subheader(group_title)
        visible_cards = [
            (index, page, description)
            for index, (page, description) in enumerate(cards)
            if page in page_names_set
        ]
        for row_start in range(0, len(visible_cards), 3):
            columns = st.columns(3)
            for column, (index, page, description) in zip(
                columns, visible_cards[row_start : row_start + 3]
            ):
                with column:
                    with st.container(border=True):
                        st.markdown(
                            f'<div class="alluro-module-index">{group_title.upper()} / '
                            f'{index + 1:02d}</div>',
                            unsafe_allow_html=True,
                        )
                        st.markdown(f"#### {page}")
                        st.caption(description)
                        _navigation_button(
                            f"Ouvrir {page}",
                            page,
                            f"home-{group_index}-{index}",
                        )


def render_osmosis() -> None:
    st.header("Osmose inverse · parcours de procédé")
    st.write(
        "Vue d’ensemble des fonctions de la filière. Les choix de procédé et "
        "les performances dépendent des analyses, du site et des données fabricant."
    )
    stages = (
        ("01 · Captage", "Source, prise d’eau et protection contre les débris."),
        ("02 · Prétraitement", "Conditionnement, clarification et filtration selon la qualité brute."),
        ("03 · Pompe haute pression", "Élévation de pression à confirmer avec le bilan hydraulique."),
        ("04 · Membranes RO", "Séparation du perméat et du concentrat sous pression."),
        ("05 · Post-traitement", "Reminéralisation, désinfection et stockage selon l’usage."),
        ("06 · Rejet & environnement", "Gestion du concentrat, des boues et des réactifs."),
    )
    columns = st.columns(3)
    for index, (title, description) in enumerate(stages):
        with columns[index % 3]:
            with st.container(border=True):
                st.markdown(f"**{title}**")
                st.write(description)
    st.markdown(
        '<div class="alluro-note">Cette vue décrit une filière générique. Elle '
        "ne valide ni la conformité de l’eau produite ni les autorisations de rejet.</div>",
        unsafe_allow_html=True,
    )
    with st.expander("Schéma pédagogique de l’osmose inverse", expanded=True):
        st.image(
            str(STATIC_IMAGE_DIR / "reverse-osmosis-illustration.jpeg"),
            width="stretch",
            alt="Schéma pédagogique du principe et d’un élément spiralé d’osmose inverse",
        )
        st.caption(
            "Illustration fournie à titre pédagogique. Les valeurs représentées, "
            "dont la plage de pression, ne sont pas calculées ici et ne constituent "
            "pas une base de dimensionnement ; vérifier les données fabricant."
        )


def render_ro_calculator() -> None:
    st.header("Calculateur RO · pré-dimensionnement")
    _show_demo_notice()
    left, right = st.columns(2)
    with left:
        permeate_flow = st.number_input(
            "Débit de perméat visé · m³/h",
            min_value=0.01,
            value=50.0,
            step=5.0,
            key="legacy-ro-permeate-flow",
        )
        recovery_percent = st.number_input(
            "Récupération · %",
            min_value=0.1,
            max_value=99.9,
            value=75.0,
            step=1.0,
            key="legacy-ro-recovery",
        )
        design_flux = st.number_input(
            "Flux de conception · LMH",
            min_value=0.1,
            value=30.0,
            step=1.0,
            key="legacy-ro-flux",
        )
        element_area = st.number_input(
            "Surface active par élément · m²",
            min_value=0.1,
            value=37.0,
            step=1.0,
            key="legacy-ro-area",
        )
    with right:
        pressure_rise = st.number_input(
            "Hausse de pression pompe · bar",
            min_value=0.1,
            value=12.0,
            step=1.0,
            key="legacy-ro-pressure",
        )
        pump_efficiency = st.number_input(
            "Rendement pompe · %",
            min_value=1.0,
            max_value=100.0,
            value=80.0,
            key="legacy-ro-pump-eff",
        )
        motor_efficiency = st.number_input(
            "Rendement moteur · %",
            min_value=1.0,
            max_value=100.0,
            value=95.0,
            key="legacy-ro-motor-eff",
        )
        vfd_efficiency = st.number_input(
            "Rendement variateur · %",
            min_value=1.0,
            max_value=100.0,
            value=97.0,
            key="legacy-ro-vfd-eff",
        )

    inputs = ROCalculationInputs(
        permeate_flow_m3h=Decimal(str(permeate_flow)),
        recovery_fraction=Decimal(str(recovery_percent / 100)),
        design_flux_lmh=Decimal(str(design_flux)),
        element_area_m2=Decimal(str(element_area)),
        pump_pressure_rise_bar=Decimal(str(pressure_rise)),
        pump_efficiency_fraction=Decimal(str(pump_efficiency / 100)),
        motor_efficiency_fraction=Decimal(str(motor_efficiency / 100)),
        vfd_efficiency_fraction=Decimal(str(vfd_efficiency / 100)),
    )
    try:
        result = calculate_screening(inputs)
    except (TypeError, ValueError) as exc:
        _show_input_error(str(exc))
        return

    first, second, third = st.columns(3)
    first.metric("Débit d’alimentation", f"{result.feed_flow_m3h:.2f} m³/h")
    second.metric("Débit de concentrat", f"{result.concentrate_flow_m3h:.2f} m³/h")
    third.metric("Récupération", f"{result.recovery_percent:.1f} %")
    first, second, third = st.columns(3)
    first.metric("Éléments estimés", f"{result.element_count}")
    second.metric("Puissance électrique pompe HP", f"{result.pump_electrical_power_kw:.2f} kW")
    third.metric("SEC · pompe HP seule", f"{result.specific_energy_kwh_m3:.3f} kWh/m³")
    st.caption(
        f"Surface active estimée : {result.total_membrane_area_m2:.1f} m² · "
        f"flux moyen après arrondi : {result.average_flux_lmh:.2f} LMH."
    )
    render_plotly_chart(
        go.Figure(
            go.Pie(
                labels=["Perméat", "Concentrat"],
                values=[
                    float(result.permeate_flow_m3h),
                    float(result.concentrate_flow_m3h),
                ],
                hole=0.58,
                sort=False,
                textinfo="percent",
                hovertemplate="%{label}: %{value:.2f} m³/h (%{percent})<extra></extra>",
                marker=dict(
                    colors=["#16A34A", "#53646B"],
                    line=dict(color="#FFFFFF", width=2),
                ),
            )
        ).update_layout(
            title="Répartition du débit d’alimentation",
            showlegend=True,
            annotations=[
                dict(
                    text=f"<b>{result.feed_flow_m3h:.2f}</b><br>m³/h alimentation",
                    x=0.5,
                    y=0.5,
                    showarrow=False,
                )
            ],
        )
    )
    report_rows = (
        ("Perméat", f"{result.permeate_flow_m3h:.2f}", "m³/h", ""),
        ("Alimentation", f"{result.feed_flow_m3h:.2f}", "m³/h", ""),
        ("Concentrat", f"{result.concentrate_flow_m3h:.2f}", "m³/h", ""),
        ("Récupération", f"{result.recovery_percent:.2f}", "%", ""),
        ("Nombre d’éléments estimé", str(result.element_count), "éléments", ""),
        ("Surface active estimée", f"{result.total_membrane_area_m2:.2f}", "m²", ""),
        ("Flux moyen", f"{result.average_flux_lmh:.2f}", "LMH", ""),
        ("Puissance électrique pompe HP", f"{result.pump_electrical_power_kw:.2f}", "kW", ""),
        ("SEC pompe HP seule", f"{result.specific_energy_kwh_m3:.3f}", "kWh/m³", ""),
    )
    pdf = build_pdf_report(
        title="Calcul indicatif RO",
        rows=report_rows,
        notes=(
            "Qf = Qp / Y ; Qc = Qf − Qp ; N = ceil(Qp × 1 000 / (J × A)).",
            "Pel = Qf × ΔP / (36 × ηpompe × ηmoteur × ηvariateur).",
            "Pas de projection élément par élément, de sélection membrane ou de validation des courbes/NPSH pompe.",
        ),
        chart_series=(
            ChartSeries(
                "Débits · m³/h",
                (
                    float(result.feed_flow_m3h),
                    float(result.permeate_flow_m3h),
                    float(result.concentrate_flow_m3h),
                ),
                NAVY,
            ),
        ),
    )
    st.download_button(
        "Télécharger la fiche de calcul RO",
        pdf,
        file_name="alluro-calcul-ro.pdf",
        mime="application/pdf",
        key="legacy-ro-report",
    )


def render_simulation_3d() -> None:
    st.header("Simulation 3D · schéma pédagogique RO")
    _show_demo_notice()
    left, right = st.columns(2)
    with left:
        permeate_flow = st.number_input(
            "Débit de perméat représenté · m³/h",
            min_value=0.1,
            value=50.0,
            key="3d-permeate-flow",
        )
    with right:
        recovery = st.number_input(
            "Récupération représentée · %",
            min_value=0.1,
            max_value=99.9,
            value=75.0,
            key="3d-recovery",
        )
    feed_flow = permeate_flow / (recovery / 100)
    concentrate_flow = feed_flow - permeate_flow

    nodes = {
        "Captage": (0, 0, 0),
        "Prétraitement": (1, 0, 0),
        "Pompe HP": (2, 0, 0),
        "Rack membranaire": (3, 0, 0),
        "Perméat": (4, -1, 0.6),
        "Concentrat": (4, 1, -0.6),
    }
    figure = go.Figure()
    for start, finish, label, flow, color in (
        ("Captage", "Prétraitement", "Eau brute", feed_flow, "#143746"),
        ("Prétraitement", "Pompe HP", "Eau prétraitée", feed_flow, "#143746"),
        ("Pompe HP", "Rack membranaire", "Alimentation RO", feed_flow, "#143746"),
        ("Rack membranaire", "Perméat", "Perméat", permeate_flow, "#16A34A"),
        ("Rack membranaire", "Concentrat", "Concentrat", concentrate_flow, "#F59E0B"),
    ):
        x1, y1, z1 = nodes[start]
        x2, y2, z2 = nodes[finish]
        figure.add_trace(
            go.Scatter3d(
                x=[x1, x2],
                y=[y1, y2],
                z=[z1, z2],
                mode="lines",
                line=dict(color=color, width=8),
                name=label,
                hovertemplate=f"{label}<br>Débit illustratif : {flow:.2f} m³/h<extra></extra>",
            )
        )
    figure.add_trace(
        go.Scatter3d(
            x=[point[0] for point in nodes.values()],
            y=[point[1] for point in nodes.values()],
            z=[point[2] for point in nodes.values()],
            text=list(nodes),
            mode="markers+text",
            textposition="top center",
            marker=dict(size=7, color=NAVY),
            name="Équipements",
            hovertemplate="%{text}<extra></extra>",
        )
    )
    figure.update_layout(
        title="Filière RO · schéma de procédé 3D",
        scene=dict(
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            zaxis=dict(visible=False),
            aspectmode="manual",
            aspectratio=dict(x=2.5, y=1.5, z=1),
        ),
        margin=dict(l=0, r=0, t=50, b=0),
        legend=dict(orientation="h"),
        height=560,
    )
    render_plotly_chart(figure)
    st.metric("Débit d’alimentation illustratif", f"{feed_flow:.2f} m³/h")
    st.metric("Débit de concentrat illustratif", f"{concentrate_flow:.2f} m³/h")
    st.caption(
        "Maquette de procédé rotative et zoomable. Les positions sont schématiques ; "
        "aucune géométrie d’usine ni dynamique de flux n’est calculée."
    )


def render_p6_schedule() -> None:
    st.header("Planning P6 · brouillon générique exportable")
    st.markdown(
        '<div class="alluro-note"><strong>Pas de génération Gemini dans ce module.</strong> '
        "Ce planning déterministe est un point de départ à vérifier dans Primavera P6.</div>",
        unsafe_allow_html=True,
    )
    project_name = st.text_input(
        "Nom du projet",
        value="Station RO de démonstration",
        max_chars=80,
    )
    project_id = st.text_input(
        "Project ID P6",
        value="RO-DEMO",
        max_chars=20,
        help=(
            "Cet identifiant est exporté dans PROJECT.proj_short_name. "
            "Choisissez un code disponible dans votre base Primavera P6."
        ),
    )
    first, second = st.columns(2)
    with first:
        start_date = st.date_input("Date de début", value=date.today())
    with second:
        workdays = st.selectbox("Jours ouvrés par semaine", [5, 6], index=0)
    phase_definitions = (
        ("Faisabilité", ResourceRole.PROJECT_MANAGER),
        ("Conception RO", ResourceRole.RO_PROCESS_ENGINEER),
        ("Achats", ResourceRole.PROCUREMENT_SPECIALIST),
        ("Réalisation", ResourceRole.SITE_SUPERVISOR),
        ("Mise en service", ResourceRole.COMMISSIONING_ENGINEER),
        ("Exploitation initiale", ResourceRole.OPERATIONS_ENGINEER),
    )
    st.subheader("Durées estimatives · jours ouvrés")
    duration_columns = st.columns(3)
    durations = []
    for index, (phase_name, _role) in enumerate(phase_definitions):
        with duration_columns[index % 3]:
            durations.append(
                st.number_input(
                    phase_name,
                    min_value=1,
                    max_value=260,
                    value=(15, 30, 25, 60, 20, 10)[index],
                    step=1,
                    key=f"p6-duration-{index}",
                )
            )

    activities = []
    for index, ((phase_name, role), duration) in enumerate(
        zip(phase_definitions, durations),
        start=1,
    ):
        activities.append(
            ScheduleActivity(
                activity_code=f"RO{index:02d}A01",
                phase_number=index,
                name=f"{phase_name} · estimation à confirmer",
                duration_workdays=int(duration),
                predecessors=[] if index == 1 else [f"RO{index - 1:02d}A01"],
                resources=[
                    ResourceAssignment(
                        role=role,
                        units_per_hour=Decimal("0.5"),
                    )
                ],
            )
        )
    try:
        if not project_id.strip():
            raise ValueError("Le Project ID P6 ne peut pas être vide.")
        proposal = ScheduleProposal(
            assumptions=[
                "Phases séquentielles et durées génériques à confirmer par le chef de projet."
            ],
            activities=activities,
        )
        plan = compile_schedule(
            project_name=project_name.strip() or "Projet RO à nommer",
            start_date=start_date,
            working_days_per_week=workdays,
            proposal=proposal,
            project_code=project_id.strip(),
        )
        xer_bytes = build_xer_bytes(plan)
    except (TypeError, ValueError, XerExportError) as exc:
        _show_input_error(f"Planning non exportable : {exc}")
        return

    st.metric("Project ID exporté dans le XER", plan.project_code)
    st.metric("Fin indicative", plan.finish.strftime("%d/%m/%Y"))
    gantt = go.Figure()
    for item in plan.activities:
        gantt.add_trace(
            go.Scatter(
                x=[item.start, item.finish],
                y=[item.activity.name, item.activity.name],
                mode="lines",
                line=dict(color=NAVY, width=14),
                name=f"Phase {item.activity.phase_number}",
                showlegend=False,
                hovertemplate=(
                    f"{item.activity.name}<br>Début : {item.start:%d/%m/%Y}"
                    f"<br>Fin : {item.finish:%d/%m/%Y}<extra></extra>"
                ),
            )
        )
    gantt.update_layout(
        title="Séquence de phases · calendrier indicatif",
        xaxis=dict(type="date", title="Date"),
        yaxis=dict(autorange="reversed", title="Activité"),
        height=440,
        margin=dict(l=20, r=20, t=50, b=20),
    )
    render_plotly_chart(gantt)
    st.download_button(
        f"Télécharger le fichier XER P6 {XER_TARGET_VERSION}",
        data=xer_bytes,
        file_name="alluro-planning-ro.xer",
        mime="application/octet-stream",
        key="legacy-p6-export",
    )
    st.caption(
        "Ressources génériques à 0,5 ETP, sans coûts ni congés. "
        "Vérifier calendriers, dépendances, charges, dates et import dans P6."
    )


def render_evm_dashboard() -> None:
    st.header("Pilotage EVM · tableau de bord")
    _show_demo_notice()
    st.caption(
        f"Tous les montants sont en {COST_CURRENCY}. Les valeurs de démonstration "
        f"sont converties au taux indicatif 1 EUR ≈ {EUR_TO_DZD_REFERENCE_RATE} DZD."
    )
    unit = COST_CURRENCY
    monetary_step = float(convert_eur_to_dzd(Decimal("10000")))
    left, right = st.columns(2)
    with left:
        planned = st.number_input(
            "PV · valeur planifiée · DZD",
            min_value=0.01,
            value=float(convert_eur_to_dzd(Decimal("500000"))),
            step=monetary_step,
        )
        earned = st.number_input(
            "EV · valeur acquise · DZD",
            min_value=0.0,
            value=float(convert_eur_to_dzd(Decimal("450000"))),
            step=monetary_step,
        )
        actual = st.number_input(
            "AC · coût réel · DZD",
            min_value=0.01,
            value=float(convert_eur_to_dzd(Decimal("520000"))),
            step=monetary_step,
        )
    with right:
        warning = st.number_input(
            "Seuil d’alerte orange", min_value=0.0001, value=0.8, step=0.05
        )
        target = st.number_input(
            "Seuil cible vert", min_value=0.0002, value=1.0, step=0.05
        )
    try:
        metrics = calculate_evm(
            planned_value=Decimal(str(planned)),
            earned_value=Decimal(str(earned)),
            actual_cost=Decimal(str(actual)),
            warning_threshold=Decimal(str(warning)),
            target_threshold=Decimal(str(target)),
        )
    except (TypeError, ValueError) as exc:
        _show_input_error(f"Entrées EVM à corriger : {exc}")
        return

    first, second = st.columns(2)
    with first:
        st.metric("SPI · performance délai", f"{metrics.spi:.3f}")
        _show_status(metrics.spi_status)
    with second:
        st.metric("CPI · performance coût", f"{metrics.cpi:.3f}")
        _show_status(metrics.cpi_status)
    first, second = st.columns(2)
    first.metric("SV · écart délai", f"{metrics.schedule_variance:,.2f} {unit}")
    second.metric("CV · écart coût", f"{metrics.cost_variance:,.2f} {unit}")
    st.caption(
        "SPI = EV / PV ; CPI = EV / AC ; SV = EV − PV ; CV = EV − AC. "
        "PV, EV et AC doivent être en DZD et partager la même date d’état."
    )
    pdf = build_pdf_report(
        title="Synthèse de pilotage EVM",
        rows=(
            ("PV · valeur planifiée", f"{metrics.planned_value:,.2f}", unit, ""),
            ("EV · valeur acquise", f"{metrics.earned_value:,.2f}", unit, ""),
            ("AC · coût réel", f"{metrics.actual_cost:,.2f}", unit, ""),
            ("SPI", f"{metrics.spi:.3f}", "-", metrics.spi_status),
            ("CPI", f"{metrics.cpi:.3f}", "-", metrics.cpi_status),
            ("SV", f"{metrics.schedule_variance:,.2f}", unit, ""),
            ("CV", f"{metrics.cost_variance:,.2f}", unit, ""),
        ),
        notes=(
            "Seuils d’état saisis pour cette analyse ; ils ne sont pas imposés comme une norme.",
            "L’analyse EVM ne recalcule ni chemin critique ni dates de planning.",
        ),
        chart_series=(
            ChartSeries(
                "Valeurs · devise",
                (
                    float(metrics.planned_value),
                    float(metrics.earned_value),
                    float(metrics.actual_cost),
                ),
                NAVY,
            ),
        ),
    )
    st.download_button(
        "Télécharger la synthèse EVM",
        pdf,
        file_name="alluro-synthese-evm.pdf",
        mime="application/pdf",
        key="legacy-evm-report",
    )


def render_methodology() -> None:
    st.header("Méthodologie, hypothèses & limites")
    st.write(
        "La plateforme distingue les calculs déterministes, les démonstrations "
        "visuelles et les hypothèses de projet. Aucun résultat n’est une validation constructeur."
    )
    with st.expander("Architecture et données", expanded=True):
        st.markdown(
            """
            - Une interface Streamlit unique regroupe les modules historiques et nouveaux.
            - Les calculs déterministes sont dans `modules/` ou réutilisent les moteurs RO, EVM et P6 existants.
            - Les saisies ne sont pas enregistrées dans un dossier projet partagé ni une base centralisée.
            - Le planning Streamlit exporte un XER générique sans appeler un service d’IA.
            """
        )
    with st.expander("Calculs indicatifs RO et hydraulique"):
        st.markdown(
            """
            - `Qf = Qp / Y` et `Qc = Qf − Qp`.
            - `N = ceil(Qp × 1 000 / (J × A))`.
            - `Pel = Qf × ΔP / (36 × ηpompe × ηmoteur × ηvariateur)`.
            - Darcy–Weisbach utilise un facteur de frottement explicite ; Hazen–Williams est une formule empirique pour l’eau.
            - LSI/RSI, DN et PN sont des criblages, pas des validations de conception.
            """
        )
    with st.expander("Pilotage, risques & HSE"):
        st.markdown(
            """
            - `SPI = EV / PV`, `CPI = EV / AC` et `EAC = BAC / CPI`.
            - Les seuils d’indicateurs doivent être définis ou confirmés pour le projet.
            - Les bandes P×I et SDI₁₅ de démonstration doivent être remplacées par les critères approuvés.
            - L’extrapolation EVM ne remplace pas le planning Primavera P6 ni son chemin critique.
            """
        )
    st.markdown(
        '<div class="alluro-note" style="border-inline-start-color:#F59E0B">'
        "<strong>À valider :</strong> compléter la plateforme par des références "
        "de projet, des données fabricant et une revue d’ingénieur avant tout "
        "usage de conception ou d’achat.</div>",
        unsafe_allow_html=True,
    )
