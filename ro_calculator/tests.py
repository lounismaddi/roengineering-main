from decimal import Decimal

from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse

from .calculations import ROCalculationInputs, calculate_screening


def sample_inputs(**overrides) -> ROCalculationInputs:
    values = {
        "permeate_flow_m3h": Decimal("50"),
        "recovery_fraction": Decimal("0.75"),
        "design_flux_lmh": Decimal("30"),
        "element_area_m2": Decimal("37"),
        "pump_pressure_rise_bar": Decimal("12"),
        "pump_efficiency_fraction": Decimal("0.8"),
        "motor_efficiency_fraction": Decimal("0.95"),
        "vfd_efficiency_fraction": Decimal("0.97"),
    }
    values.update(overrides)
    return ROCalculationInputs(**values)


COMPLETE_ION_ANALYSIS = {
    "calcium_mg_l": Decimal("0"),
    "magnesium_mg_l": Decimal("0"),
    "sodium_mg_l": Decimal("229.9"),
    "potassium_mg_l": Decimal("0"),
    "barium_mg_l": Decimal("0"),
    "strontium_mg_l": Decimal("0"),
    "chloride_mg_l": Decimal("354.5"),
    "sulfate_mg_l": Decimal("0"),
    "bicarbonate_mg_l": Decimal("0"),
    "carbonate_mg_l": Decimal("0"),
    "nitrate_mg_l": Decimal("0"),
    "fluoride_mg_l": Decimal("0"),
    "silica_mg_l": Decimal("0"),
}


class CalculationTests(SimpleTestCase):
    def test_water_balance_and_element_rounding(self):
        result = calculate_screening(sample_inputs())

        self.assertAlmostEqual(
            float(result.feed_flow_m3h), float(result.permeate_flow_m3h + result.concentrate_flow_m3h)
        )
        self.assertAlmostEqual(float(result.feed_flow_m3h), 66.6666666667)
        self.assertAlmostEqual(float(result.concentrate_flow_m3h), 16.6666666667)
        self.assertEqual(result.element_count, 46)
        self.assertAlmostEqual(
            float(result.average_flux_lmh),
            float(
                result.permeate_flow_m3h
                * Decimal("1000")
                / (Decimal(result.element_count) * Decimal("37"))
            ),
        )

    def test_pump_power_and_specific_energy(self):
        result = calculate_screening(sample_inputs())
        expected_shaft_kw = (
            result.feed_flow_m3h
            * Decimal("12")
            / (Decimal("36") * Decimal("0.8"))
        )
        expected_electrical_kw = expected_shaft_kw / (
            Decimal("0.95") * Decimal("0.97")
        )

        self.assertEqual(result.pump_shaft_power_kw, expected_shaft_kw)
        self.assertEqual(result.pump_electrical_power_kw, expected_electrical_kw)
        self.assertEqual(
            result.specific_energy_kwh_m3,
            expected_electrical_kw / Decimal("50"),
        )

    def test_optional_tds_values_close_the_salt_mass_balance(self):
        result = calculate_screening(
            sample_inputs(
                feed_tds_mg_l=Decimal("3000"),
                permeate_tds_mg_l=Decimal("100"),
            )
        )

        assert result.concentrate_tds_mg_l is not None
        assert result.feed_salt_mass_kg_h is not None
        assert result.permeate_salt_mass_kg_h is not None
        assert result.concentrate_salt_mass_kg_h is not None
        self.assertAlmostEqual(float(result.concentrate_tds_mg_l), 11700.0)
        self.assertAlmostEqual(float(result.feed_salt_mass_kg_h), 200.0)
        self.assertAlmostEqual(float(result.permeate_salt_mass_kg_h), 5.0)
        self.assertAlmostEqual(float(result.concentrate_salt_mass_kg_h), 195.0)
        self.assertAlmostEqual(
            float(result.feed_salt_mass_kg_h),
            float(result.permeate_salt_mass_kg_h + result.concentrate_salt_mass_kg_h),
        )

    def test_salt_balance_is_omitted_when_tds_is_not_supplied(self):
        result = calculate_screening(sample_inputs())

        self.assertIsNone(result.concentrate_tds_mg_l)
        self.assertIsNone(result.feed_salt_mass_kg_h)

    def test_complete_ion_analysis_calculates_ideal_osmotic_pressure_and_balance(self):
        result = calculate_screening(
            sample_inputs(
                **COMPLETE_ION_ANALYSIS,
                design_temperature_c=Decimal("25"),
                elements_per_pressure_vessel=6,
            )
        )

        self.assertAlmostEqual(
            float(result.feed_ideal_osmotic_pressure_bar),
            0.4957,
            places=3,
        )
        self.assertAlmostEqual(
            float(result.ionic_charge_balance_error_percent),
            0,
            places=4,
        )
        self.assertEqual(result.estimated_pressure_vessel_count, 8)

    def test_partial_ion_analysis_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "complete ionic analysis"):
            calculate_screening(
                sample_inputs(
                    sodium_mg_l=Decimal("100"),
                    design_temperature_c=Decimal("25"),
                )
            )

    def test_unordered_temperature_range_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "temperatures"):
            calculate_screening(
                sample_inputs(
                    minimum_temperature_c=Decimal("28"),
                    design_temperature_c=Decimal("25"),
                    maximum_temperature_c=Decimal("18"),
                )
            )

    def test_invalid_recovery_and_nonpositive_flow_are_rejected(self):
        for recovery in (Decimal("0"), Decimal("1"), Decimal("1.1")):
            with self.subTest(recovery=recovery), self.assertRaises(ValueError):
                calculate_screening(
                    sample_inputs(recovery_fraction=recovery)
                )

        with self.assertRaises(ValueError):
            calculate_screening(
                sample_inputs(permeate_flow_m3h=Decimal("-1"))
            )

    def test_nonpositive_pump_pressure_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_screening(
                sample_inputs(pump_pressure_rise_bar=Decimal("0"))
            )


FORM_DATA = {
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
    "minimum_temperature_c": "18",
    "design_temperature_c": "23",
    "maximum_temperature_c": "28",
    "feed_ph": "7.2",
    "sdi15": "2",
    "turbidity_ntu": "0.3",
    "elements_per_pressure_vessel": "6",
}


class CalculatorViewTests(TestCase):
    def test_get_displays_blank_inputs_and_an_initial_instruction(self):
        response = self.client.get(reverse("ro_calculator:calculator"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Renseignez les champs requis")
        self.assertContains(response, 'name="permeate_flow_m3h"')
        self.assertNotContains(response, 'value="50"')

    def test_valid_post_renders_calculation_and_preserves_input(self):
        response = self.client.post(
            reverse("ro_calculator:calculator"),
            FORM_DATA,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Débit de concentrat")
        self.assertContains(response, "Puissance électrique")
        self.assertContains(response, "11700,0 mg/L")
        self.assertContains(response, "Nombre arithmétique estimé de tubes")
        self.assertContains(response, ">8<", html=False)
        self.assertContains(response, 'value="50"')
        self.assertContains(response, "Télécharger le rapport PDF")

    def test_report_endpoint_downloads_a_signed_pdf_for_the_submitted_case(self):
        response = self.client.post(
            reverse("ro_calculator:calculator"),
            FORM_DATA,
        )

        report_response = self.client.get(response.context["report_url"])

        self.assertEqual(report_response.status_code, 200)
        self.assertEqual(report_response["Content-Type"], "application/pdf")
        self.assertIn(b"%PDF-", report_response.content[:10])
        self.assertIn(
            'attachment; filename="estimation-ro-alluro.pdf"',
            report_response["Content-Disposition"],
        )
        self.assertEqual(report_response["Cache-Control"], "private, no-store")

    def test_complete_ion_form_displays_only_screening_chemistry_results(self):
        data = {
            **FORM_DATA,
            **{name: str(value) for name, value in COMPLETE_ION_ANALYSIS.items()},
        }

        response = self.client.post(
            reverse("ro_calculator:calculator"),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pression osmotique idéale estimée")
        self.assertContains(response, "Écart de bilan ionique")
        self.assertContains(response, "0,00 %")

    def test_scenarios_can_be_compared_and_cleared_in_the_current_session(self):
        first_response = self.client.post(
            reverse("ro_calculator:calculator"),
            {**FORM_DATA, "action": "compare"},
        )
        second_response = self.client.post(
            reverse("ro_calculator:calculator"),
            {
                **FORM_DATA,
                "permeate_flow_m3h": "40",
                "action": "compare",
            },
        )

        self.assertContains(first_response, "Scénario 1")
        self.assertContains(second_response, "Scénario 2")
        self.assertContains(second_response, "40,00")

        clear_response = self.client.post(
            reverse("ro_calculator:calculator"),
            {"action": "clear_comparison"},
        )

        self.assertEqual(clear_response.status_code, 200)
        self.assertNotContains(clear_response, "Scénario 1")
        self.assertNotContains(clear_response, "Comparaison temporaire des scénarios")

    def test_report_endpoint_rejects_an_invalid_signature(self):
        response = self.client.get(
            reverse("ro_calculator:report"),
            {"token": "invalid-token"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "a expiré", status_code=400)

    def test_report_download_requires_the_originating_session(self):
        response = self.client.post(
            reverse("ro_calculator:calculator"),
            FORM_DATA,
        )

        other_client_response = Client().get(response.context["report_url"])

        self.assertEqual(other_client_response.status_code, 400)
        self.assertContains(
            other_client_response,
            "Ce rapport a expiré",
            status_code=400,
        )

    def test_calculation_results_open_the_3d_page_with_the_same_values(self):
        response = self.client.post(
            reverse("ro_calculator:calculator"),
            FORM_DATA,
        )
        simulation_response = self.client.get(response.context["simulation_url"])

        self.assertEqual(simulation_response.status_code, 200)
        self.assertContains(
            simulation_response,
            "Résultats associés au calcul indicatif",
        )
        self.assertContains(simulation_response, "50.00 m³/h")
        self.assertContains(simulation_response, "66.67 m³/h")
        self.assertContains(simulation_response, "16.67 m³/h")
        self.assertContains(simulation_response, ">46<", html=False)
        self.assertContains(simulation_response, ">8<", html=False)
        self.assertContains(simulation_response, "11700.0 mg/L")

    def test_htmx_post_returns_only_the_calculator_widget(self):
        response = self.client.post(
            reverse("ro_calculator:calculator"),
            FORM_DATA,
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "<!doctype html", html=False)
        self.assertContains(response, "Résultats de présélection")
        self.assertContains(
            response,
            "Voir ces résultats dans la simulation 3D",
        )

    def test_invalid_recovery_shows_inline_error_and_keeps_value(self):
        data = {**FORM_DATA, "recovery_percent": "100"}
        response = self.client.post(
            reverse("ro_calculator:calculator"),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "strictement comprise entre 0 et 100 %")
        self.assertContains(response, 'value="100"')
        self.assertNotContains(response, "Résultats de présélection")

    def test_permeate_tds_requires_feed_tds(self):
        data = {**FORM_DATA, "feed_tds_mg_l": ""}
        response = self.client.post(
            reverse("ro_calculator:calculator"),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Le TDS d’alimentation est requis si le TDS du perméat est fourni.",
        )
        self.assertNotContains(response, "Résultats de présélection")

    def test_feed_tds_can_be_recorded_without_calculating_a_salt_balance(self):
        data = {**FORM_DATA, "permeate_tds_mg_l": ""}
        response = self.client.post(
            reverse("ro_calculator:calculator"),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Résultats de présélection")
        self.assertNotContains(response, "Bilan de sel indicatif (TDS)")

    def test_partial_ion_analysis_is_rejected(self):
        data = {
            **FORM_DATA,
            **{
                name: ""
                for name in (
                    "calcium_mg_l",
                    "magnesium_mg_l",
                    "sodium_mg_l",
                    "potassium_mg_l",
                    "barium_mg_l",
                    "strontium_mg_l",
                    "chloride_mg_l",
                    "sulfate_mg_l",
                    "bicarbonate_mg_l",
                    "carbonate_mg_l",
                    "nitrate_mg_l",
                    "fluoride_mg_l",
                    "silica_mg_l",
                )
            },
            "sodium_mg_l": "100",
        }
        response = self.client.post(
            reverse("ro_calculator:calculator"),
            data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "renseignez l’analyse complète")
        self.assertNotContains(response, "Résultats de présélection")

    def test_post_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(
            reverse("ro_calculator:calculator"),
            FORM_DATA,
        )

        self.assertEqual(response.status_code, 403)
