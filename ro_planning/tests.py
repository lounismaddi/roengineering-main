import csv
import io
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.core.cache import cache
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from pydantic import ValidationError

from .roles import ResourceRole
from .schedule import compile_schedule
from .schemas import (
    AnalysisCitation,
    AnalysisFinding,
    AnalysisRecommendation,
    DimensioningProposal,
    ROAnalysis,
    ResourceAssignment,
    ScheduleActivity,
    ScheduleProposal,
)
from .xer_export import XER_TARGET_VERSION, build_xer_bytes

GEMINI_SETTINGS = {
    "GEMINI_API_KEY": "test-key-not-a-real-secret",
    "GEMINI_MODEL": "gemini-3.8-flash",
    "GEMINI_PLANNING_ENABLED": True,
}


def sample_proposal() -> ScheduleProposal:
    roles = (
        ResourceRole.PROJECT_MANAGER,
        ResourceRole.RO_PROCESS_ENGINEER,
        ResourceRole.CIVIL_ENGINEER,
        ResourceRole.PROCUREMENT_SPECIALIST,
        ResourceRole.SITE_SUPERVISOR,
        ResourceRole.COMMISSIONING_ENGINEER,
    )
    activities = []
    predecessor = []
    for phase_number, role in enumerate(roles, start=1):
        activity_code = f"RO{phase_number:02d}A01"
        activities.append(
            ScheduleActivity(
                activity_code=activity_code,
                phase_number=phase_number,
                name=f"Activité estimative phase {phase_number}",
                duration_workdays=2,
                predecessors=predecessor,
                resources=[
                    ResourceAssignment(
                        role=role,
                        units_per_hour=Decimal("0.5"),
                    )
                ],
            )
        )
        predecessor = [activity_code]
    return ScheduleProposal(
        assumptions=["Durées et charges génériques à confirmer par l’équipe projet."],
        activities=activities,
    )


def sample_analysis() -> ROAnalysis:
    return ROAnalysis(
        summary=(
            "Les résultats permettent une présélection hydraulique, "
            "mais plusieurs données de conception restent à confirmer."
        ),
        findings=[
            AnalysisFinding(
                title="Flux moyen indicatif",
                observation="Le flux est issu du calcul arithmétique de la page.",
                implication="Il ne confirme pas les limites de la membrane choisie.",
            )
        ],
        recommendations=[
            AnalysisRecommendation(
                priority="haute",
                action="Compléter et vérifier l’analyse de l’eau brute.",
                rationale="Ces données sont nécessaires pour vérifier le procédé.",
            )
        ],
        dimensioning_proposals=[
            DimensioningProposal(
                equipment="Éléments membranaires",
                proposal="46 éléments estimés, à confirmer par projection.",
                unit="éléments",
                basis="Le nombre vient du calcul indicatif transmis par l’application.",
                limitations="Aucun étage ni débit par élément n’est vérifié.",
            )
        ],
        missing_inputs=["Analyse ionique complète"],
        citations=[
            AnalysisCitation(
                reference_id="ro_screening_basis",
                section="Bilans et présélection",
            )
        ],
    )


def parse_xer(data: bytes):
    rows = csv.reader(
        io.StringIO(data.decode("cp1252"), newline=""),
        delimiter="\t",
    )
    tables = {}
    table_name = None
    fields = None
    for row in rows:
        if not row:
            continue
        if row[0] == "%T":
            table_name = row[1]
            tables[table_name] = []
        elif row[0] == "%F":
            fields = row[1:]
        elif row[0] == "%R":
            if table_name is None or fields is None:
                raise AssertionError("XER data row preceded table fields.")
            if len(fields) != len(row) - 1:
                raise AssertionError(f"Bad row width in {table_name}.")
            tables[table_name].append(dict(zip(fields, row[1:])))
    return tables


class ScheduleProposalTests(SimpleTestCase):
    def test_resource_fraction_schema_is_a_single_number_for_gemini(self):
        resource_schema = ScheduleProposal.model_json_schema()["$defs"][
            "ResourceAssignment"
        ]["properties"]["units_per_hour"]

        self.assertEqual(resource_schema["type"], "number")
        self.assertNotIn("anyOf", resource_schema)

    def test_requires_all_six_phases_and_a_valid_dependency_chain(self):
        proposal = sample_proposal()

        self.assertEqual(
            {activity.phase_number for activity in proposal.activities},
            {1, 2, 3, 4, 5, 6},
        )

        cyclic_activities = list(proposal.activities)
        first = cyclic_activities[0].model_copy(
            update={"predecessors": ["RO01A02"]}
        )
        cyclic_activities[0] = first
        cyclic_activities.append(
            ScheduleActivity(
                activity_code="RO01A02",
                phase_number=1,
                name="Boucle estimative phase 1",
                duration_workdays=1,
                predecessors=["RO01A01"],
                resources=[
                    ResourceAssignment(
                        role=ResourceRole.PROJECT_MANAGER,
                        units_per_hour=Decimal("0.5"),
                    )
                ],
            )
        )
        with self.assertRaises(ValidationError):
            ScheduleProposal(
                assumptions=proposal.assumptions,
                activities=cyclic_activities,
            )

    def test_rejects_resource_load_outside_one_full_time_unit(self):
        with self.assertRaises(ValidationError):
            ResourceAssignment(
                role=ResourceRole.PROJECT_MANAGER,
                units_per_hour=Decimal("1.01"),
            )


class ScheduleCompilationTests(SimpleTestCase):
    def test_finish_to_start_dates_respect_working_calendar(self):
        proposal = sample_proposal()
        plan = compile_schedule(
            "Station d’essai RO",
            date(2026, 1, 2),
            5,
            proposal,
            project_code="RO-260102-ABC123",
            id_base=100_000_000,
        )

        self.assertEqual(plan.activities[0].start.date(), date(2026, 1, 2))
        self.assertEqual(plan.activities[0].finish.date(), date(2026, 1, 5))
        self.assertEqual(plan.activities[1].start.date(), date(2026, 1, 6))
        self.assertEqual(plan.finish.date(), date(2026, 1, 19))

    def test_xer_contains_six_wbs_phases_dependencies_and_resource_loading(self):
        plan = compile_schedule(
            "Station d’essai RO",
            date(2026, 1, 2),
            5,
            sample_proposal(),
            project_code="RO-260102-ABC123",
            id_base=100_000_000,
        )
        data = build_xer_bytes(plan)
        decoded = data.decode("cp1252")
        tables = parse_xer(data)

        self.assertTrue(decoded.startswith(f"ERMHDR\t{XER_TARGET_VERSION}\t"))
        self.assertIn("Station d’essai RO", decoded)
        self.assertEqual(
            tables["PROJECT"][0]["proj_short_name"],
            "RO-260102-ABC123",
        )
        self.assertTrue(tables["PROJECT"][0]["proj_id"].isdigit())
        self.assertEqual(len(tables["PROJWBS"]), 7)
        self.assertEqual(len(tables["TASK"]), 6)
        self.assertEqual(len(tables["TASKPRED"]), 5)
        self.assertEqual(len(tables["RSRC"]), 6)
        self.assertEqual(len(tables["TASKRSRC"]), 6)
        self.assertEqual(
            {row["target_qty_per_hr"] for row in tables["TASKRSRC"]},
            {"0.5"},
        )
        self.assertEqual(
            {row["target_qty"] for row in tables["TASKRSRC"]},
            {"8"},
        )
        self.assertIn("CalendarData()", tables["CALENDAR"][0]["clndr_data"])
        self.assertIn("PR_FS", decoded)
        self.assertEqual(decoded.splitlines()[-1], "%E")


class PlanningPageTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_simulation_rejects_an_invalid_calculation_result_token(self):
        response = self.client.get(
            reverse("ro_planning:simulation_3d"),
            {"calculation": "invalid-token"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(
            response,
            "Le résultat associé a expiré ou n’est pas valide.",
            status_code=400,
        )

    def valid_data(self):
        return {
            "project_name": "Station RO de démonstration",
            "start_date": "2026-01-02",
            "working_days_per_week": "5",
            "permeate_flow_m3h": "",
            "project_context": "Projet préliminaire, données de site à confirmer.",
            "action": "generate",
        }

    @override_settings(GEMINI_API_KEY="", GEMINI_PLANNING_ENABLED=False)
    def test_pages_render_and_planning_is_off_by_default(self):
        schedule_response = self.client.get(reverse("ro_planning:schedule"))
        simulation_response = self.client.get(
            reverse("ro_planning:simulation_3d")
        )

        self.assertEqual(schedule_response.status_code, 200)
        self.assertContains(
            schedule_response,
            "La génération est désactivée",
        )
        self.assertContains(schedule_response, "disabled", html=False)
        self.assertNotContains(schedule_response, GEMINI_SETTINGS["GEMINI_API_KEY"])
        self.assertContains(
            simulation_response,
            "Maquette pédagogique inspirée de la référence fournie.",
        )
        self.assertContains(simulation_response, "ro3d-flow-toggle", html=False)

    @override_settings(GEMINI_API_KEY="", GEMINI_PLANNING_ENABLED=False)
    @patch("ro_planning.views.generate_ro_analysis")
    @patch("ro_planning.views.generate_schedule_proposal")
    def test_disabled_post_never_calls_gemini(
        self,
        generate_schedule,
        generate_analysis,
    ):
        response = self.client.post(
            reverse("ro_planning:schedule"),
            {**self.valid_data(), "action": "analyze"},
        )

        self.assertEqual(response.status_code, 503)
        generate_schedule.assert_not_called()
        generate_analysis.assert_not_called()

    @override_settings(**GEMINI_SETTINGS)
    @patch("ro_planning.views.generate_schedule_proposal")
    def test_generation_previews_plan_and_downloads_signed_xer_without_second_api_call(
        self,
        generate,
    ):
        generate.return_value = sample_proposal()
        response = self.client.post(
            reverse("ro_planning:schedule"),
            self.valid_data(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Hypothèses générées par Gemini")
        self.assertContains(response, "Ingénieur procédé RO (générique)")
        self.assertContains(response, "« Préparer le planning » transmet")
        preview_token = response.context["preview_token"]
        generate.assert_called_once()

        download_response = self.client.post(
            reverse("ro_planning:schedule"),
            {
                "action": "download",
                "preview_token": preview_token,
            },
        )

        self.assertEqual(download_response.status_code, 200)
        self.assertEqual(
            download_response["Content-Type"],
            "application/octet-stream",
        )
        self.assertTrue(
            download_response["Content-Disposition"].endswith(".xer\"")
        )
        self.assertTrue(
            download_response.content.startswith(b"ERMHDR\t22.12\t")
        )
        generate.assert_called_once()

    @override_settings(**GEMINI_SETTINGS)
    @patch("ro_planning.views.generate_schedule_proposal")
    def test_rate_limit_blocks_fourth_gemini_request_in_one_hour(self, generate):
        generate.return_value = sample_proposal()
        responses = [
            self.client.post(
                reverse("ro_planning:schedule"),
                self.valid_data(),
            )
            for _ in range(4)
        ]

        self.assertEqual(
            [response.status_code for response in responses],
            [200, 200, 200, 429],
        )
        self.assertEqual(generate.call_count, 3)

    @override_settings(**GEMINI_SETTINGS)
    @patch("ro_planning.views.generate_ro_analysis")
    def test_analysis_uses_calculator_inputs_and_renders_cited_suggestions(
        self,
        generate,
    ):
        calculator_response = self.client.post(
            reverse("ro_calculator:calculator"),
            {
                "permeate_flow_m3h": "50",
                "recovery_percent": "75",
                "design_flux_lmh": "30",
                "element_area_m2": "37",
                "pump_pressure_rise_bar": "12",
                "pump_efficiency_percent": "80",
                "motor_efficiency_percent": "95",
                "vfd_efficiency_percent": "97",
                "feed_tds_mg_l": "3000",
                "permeate_tds_mg_l": "100",
                "design_temperature_c": "25",
                "elements_per_pressure_vessel": "6",
            },
        )
        planning_response = self.client.get(
            calculator_response.context["planning_url"]
        )
        self.assertEqual(planning_response.status_code, 200)
        self.assertContains(planning_response, "46")
        self.assertEqual(
            planning_response.context["form"]["permeate_flow_m3h"].value(),
            "50",
        )
        calculation_token = planning_response.context["form"][
            "calculation_context_token"
        ].value()

        generate.return_value = sample_analysis()
        analysis_data = {
            **self.valid_data(),
            "start_date": "",
            "working_days_per_week": "",
            "permeate_flow_m3h": "12.5",
            "action": "analyze",
            "calculation_context_token": calculation_token,
        }
        response = self.client.post(
            reverse("ro_planning:schedule"),
            analysis_data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Analyse et pistes de dimensionnement")
        self.assertContains(response, "46 éléments estimés")
        self.assertContains(response, "ro-screening-basis.md")
        generate.assert_called_once()
        sent_context = generate.call_args.kwargs["calculation_context"]
        self.assertEqual(
            generate.call_args.kwargs["permeate_flow_m3h"],
            "12.5",
        )
        self.assertEqual(sent_context["inputs"]["feed_tds_mg_l"], "3000")
        self.assertEqual(sent_context["results"]["element_count"], 46)

    @override_settings(**GEMINI_SETTINGS)
    @patch("ro_planning.views.generate_ro_analysis")
    def test_analysis_rejects_an_expired_or_unknown_calculation_context(
        self,
        generate,
    ):
        response = self.client.post(
            reverse("ro_planning:schedule"),
            {
                **self.valid_data(),
                "action": "analyze",
                "calculation_context_token": "invalid-token",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(
            response,
            "Le contexte du calculateur a expiré ou n’est plus disponible.",
            status_code=400,
        )
        generate.assert_not_called()

    def test_analysis_schema_restricts_citations_to_the_local_reference(self):
        citation = AnalysisCitation(
            reference_id="ro_screening_basis",
            section="Bilans et présélection",
        )

        self.assertEqual(citation.reference_id, "ro_screening_basis")
        with self.assertRaises(ValidationError):
            AnalysisCitation(
                reference_id="made_up_reference",
                section="Référence inventée",
            )

    @override_settings(**GEMINI_SETTINGS)
    @patch("ro_planning.views.generate_schedule_proposal")
    def test_invalid_preview_signature_is_rejected(self, generate):
        generate.return_value = sample_proposal()
        preview = self.client.post(
            reverse("ro_planning:schedule"),
            self.valid_data(),
        )
        token = preview.context["preview_token"]
        tampered_token = f"{token[:-1]}x"

        with self.assertLogs("ro_planning.views", level="ERROR"):
            response = self.client.post(
                reverse("ro_planning:schedule"),
                {
                    "action": "download",
                    "preview_token": tampered_token,
                },
            )

        self.assertEqual(response.status_code, 400)
        generate.assert_called_once()

    @override_settings(**GEMINI_SETTINGS)
    @patch("ro_planning.views.generate_schedule_proposal")
    def test_csrf_is_required_for_gemini_generation(self, generate):
        csrf_client = Client(enforce_csrf_checks=True)

        response = csrf_client.post(
            reverse("ro_planning:schedule"),
            self.valid_data(),
        )

        self.assertEqual(response.status_code, 403)
        generate.assert_not_called()
