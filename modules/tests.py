import unittest
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

import plotly.graph_objects as go

from modules.chart_style import ALLURO_CHART_COLORS, apply_alluro_chart_style
from modules.currency import EUR_TO_DZD_REFERENCE_RATE, convert_eur_to_dzd
from modules.evm_risks import assess_sdi15, calculate_risk_score, simulate_evm
from modules.frankfurter import convert_amount
from modules.gemini_assistant import (
    BUILD_MODE,
    MAX_QUESTION_LENGTH,
    generate_engineering_response,
)
from modules.hydraulics import calculate_pipe_losses
from modules.pdf_export import ChartSeries, build_pdf_report
from modules.sonelgaz_tariff import (
    calculate_sonelgaz_bill,
    default_period_shares_percent,
    distribute_energy_by_shares,
    estimate_reactive_energy_kvarh,
)
from modules.water_quality import (
    ION_DATA,
    calculate_ion_balance,
    calculate_pretreatment,
    calculate_scaling_indices,
    compare_energy_scenarios,
)


class CurrencyTests(unittest.TestCase):
    def test_indicative_euro_to_dzd_conversion(self):
        self.assertEqual(EUR_TO_DZD_REFERENCE_RATE, Decimal("150"))
        self.assertEqual(convert_eur_to_dzd(Decimal("1")), Decimal("150"))
        self.assertEqual(convert_eur_to_dzd(Decimal("0.18")), Decimal("27.00"))
        with self.assertRaises(ValueError):
            convert_eur_to_dzd(Decimal("NaN"))

    def test_frankfurter_conversion_uses_a_valid_positive_rate(self):
        self.assertEqual(
            convert_amount(Decimal("100"), Decimal("150.07")),
            Decimal("15007.00"),
        )
        with self.assertRaises(ValueError):
            convert_amount(Decimal("-1"), Decimal("150"))
        with self.assertRaises(ValueError):
            convert_amount(Decimal("1"), Decimal("0"))


class SonelgazTariffTests(unittest.TestCase):
    def test_time_of_use_rates_are_converted_from_centimes_to_dzd(self):
        expected_energy_costs = {
            "41": (
                {"Pointe": 1, "Pleines": 1, "Nuit": 1},
                Decimal("11.6818"),
            ),
            "42": (
                {"Pointe": 1, "Hors pointe": 1},
                Decimal("10.5266"),
            ),
            "43": (
                {"Nuit": 1, "Jour": 1},
                Decimal("5.3070"),
            ),
            "44": (
                {"Poste unique": 1},
                Decimal("3.7562"),
            ),
        }
        for tariff_code, (energy_profile, expected_cost) in expected_energy_costs.items():
            with self.subTest(tariff_code=tariff_code):
                bill = calculate_sonelgaz_bill(
                    tariff_code=tariff_code,
                    energy_kwh_by_period=energy_profile,
                    pmd_kw=0,
                    pma_kw=0,
                    reactive_energy_kvarh=10,
                )
                self.assertEqual(bill.active_energy_cost_dzd, expected_cost)

    def test_single_rate_bill_includes_energy_demand_and_fixed_charges(self):
        bill = calculate_sonelgaz_bill(
            tariff_code="44",
            energy_kwh_by_period={"Poste unique": Decimal("1000")},
            pmd_kw=100,
            pma_kw=90,
            reactive_energy_kvarh=500,
        )

        self.assertEqual(bill.active_energy_cost_dzd, Decimal("3756.2000"))
        self.assertEqual(bill.pmd_charge_dzd, Decimal("3870.00"))
        self.assertEqual(bill.pma_charge_dzd, Decimal("16252.20"))
        self.assertEqual(bill.fixed_charge_dzd, Decimal("515.65"))
        self.assertEqual(bill.total_dzd, Decimal("24394.0500"))

    def test_reactive_energy_malus_and_bonus_and_profile_validation(self):
        penalty = calculate_sonelgaz_bill(
            tariff_code="44",
            energy_kwh_by_period={"Poste unique": 1000},
            pmd_kw=0,
            pma_kw=0,
            reactive_energy_kvarh=600,
        )
        bonus = calculate_sonelgaz_bill(
            tariff_code="44",
            energy_kwh_by_period={"Poste unique": 1000},
            pmd_kw=0,
            pma_kw=0,
            reactive_energy_kvarh=400,
        )
        self.assertEqual(penalty.reactive_adjustment_dzd, Decimal("45.5300"))
        self.assertEqual(bonus.reactive_adjustment_dzd, Decimal("-9.1100"))
        self.assertEqual(
            default_period_shares_percent("41"),
            {"Pointe": 33, "Pleines": 33, "Nuit": 34},
        )
        self.assertEqual(
            sum(distribute_energy_by_shares(100, {"Pointe": 50, "Hors pointe": 50}).values()),
            Decimal("100"),
        )
        self.assertAlmostEqual(
            float(estimate_reactive_energy_kvarh(100, 1)),
            0.0,
        )
        with self.assertRaises(ValueError):
            distribute_energy_by_shares(100, {"Pointe": 40, "Hors pointe": 40})
        with self.assertRaises(ValueError):
            calculate_sonelgaz_bill(
                tariff_code="44",
                energy_kwh_by_period={"Poste unique": 1000},
                pmd_kw=15001,
                pma_kw=0,
            )


class ChartStyleTests(unittest.TestCase):
    def test_alluro_style_sets_brand_palette_without_removing_plot_data(self):
        figure = go.Figure(go.Scatter(x=[1, 2], y=[2, 3]))

        styled = apply_alluro_chart_style(figure)

        self.assertEqual(list(styled.layout.colorway), list(ALLURO_CHART_COLORS))
        self.assertEqual(len(styled.data), 1)
        self.assertEqual(styled.layout.plot_bgcolor, "#FFFFFF")


class GeminiAssistantTests(unittest.TestCase):
    def test_build_request_uses_configured_model_and_current_module_context(self):
        response = SimpleNamespace(text="Brouillon préliminaire.")
        history = [
            {"role": "user", "page": "Engineering", "content": "Décrire le lot process."}
        ]
        with patch("modules.gemini_assistant.genai.Client") as client_factory:
            client = client_factory.return_value.__enter__.return_value
            client.models.generate_content.return_value = response

            answer = generate_engineering_response(
                api_key="test-key",
                model="test-model",
                current_page="Engineering",
                mode=BUILD_MODE,
                question="Prépare une liste de livrables.",
                history=history,
            )

        self.assertEqual(answer, "Brouillon préliminaire.")
        call = client.models.generate_content.call_args.kwargs
        self.assertEqual(call["model"], "test-model")
        self.assertIn("Engineering", call["contents"])
        self.assertIn("Décrire le lot process.", call["contents"])

    def test_invalid_requests_are_rejected_before_calling_gemini(self):
        with patch("modules.gemini_assistant.genai.Client") as client_factory:
            with self.assertRaises(ValueError):
                generate_engineering_response(
                    api_key="test-key",
                    model="test-model",
                    current_page="Engineering",
                    mode=BUILD_MODE,
                    question=" ",
                )
            with self.assertRaises(ValueError):
                generate_engineering_response(
                    api_key="test-key",
                    model="test-model",
                    current_page="Engineering",
                    mode=BUILD_MODE,
                    question="x" * (MAX_QUESTION_LENGTH + 1),
                )

        client_factory.assert_not_called()


class WaterQualityTests(unittest.TestCase):
    def test_ion_balance_converts_to_meq_and_flags_imbalance_above_five_percent(self):
        balanced = {name: 0.0 for name in ION_DATA}
        balanced.update(sodium=229.9, chloride=354.5)

        result = calculate_ion_balance(balanced)

        self.assertAlmostEqual(result.cations_meq_l, 10.0, places=3)
        self.assertAlmostEqual(result.anions_meq_l, 10.0, places=3)
        self.assertEqual(result.status, "green")
        self.assertAlmostEqual(result.error_percent, 0, places=6)
        balanced["chloride"] = 325
        self.assertEqual(calculate_ion_balance(balanced).status, "orange")
        balanced["chloride"] = 300
        self.assertEqual(calculate_ion_balance(balanced).status, "red")

    def test_ion_balance_rejects_negative_and_incomplete_analyses(self):
        with self.assertRaises(ValueError):
            calculate_ion_balance({"sodium": 1.0})
        ions = {name: 0.0 for name in ION_DATA}
        ions["sodium"] = -1
        with self.assertRaises(ValueError):
            calculate_ion_balance(ions)

    def test_scaling_indices_return_finite_screening_results(self):
        result = calculate_scaling_indices(
            ph=7.4,
            temperature_c=25,
            tds_mg_l=1000,
            calcium_hardness_mg_l_as_caco3=150,
            alkalinity_mg_l_as_caco3=120,
        )

        self.assertTrue(-2 < result.lsi < 2)
        self.assertTrue(0 < result.rsi < 14)
        self.assertIn(result.lsi_status, {"green", "orange", "red"})
        with self.assertRaises(ValueError):
            calculate_scaling_indices(
                ph=7.4,
                temperature_c=25,
                tds_mg_l=0,
                calcium_hardness_mg_l_as_caco3=150,
                alkalinity_mg_l_as_caco3=120,
            )

    def test_jar_test_uses_si_volume_and_preserves_measured_turbidity(self):
        result = calculate_pretreatment(
            flow_m3_h=50,
            doses_mg_l={"coagulant": 20, "antiscalant": 2},
            tank_volume_m3=10,
            power_w=100,
            dynamic_viscosity_pa_s=0.001,
            raw_turbidity_ntu=10,
            treated_turbidity_ntu=2,
        )

        self.assertEqual(result.reagent_doses_kg_h["coagulant"], 1.0)
        self.assertEqual(result.contact_time_min, 12)
        self.assertAlmostEqual(result.velocity_gradient_s, 100)
        self.assertEqual(result.turbidity_removal_percent, 80)
        with self.assertRaises(ValueError):
            calculate_pretreatment(
                flow_m3_h=50,
                doses_mg_l={"coagulant": 20},
                tank_volume_m3=10,
                power_w=100,
                dynamic_viscosity_pa_s=0,
            )

    def test_energy_recovery_reduces_energy_and_validates_recovery(self):
        result = compare_energy_scenarios(
            permeate_flow_m3_h=50,
            recovery_fraction=0.45,
            pump_pressure_bar=60,
            pump_efficiency=0.82,
            motor_efficiency=0.95,
            vfd_efficiency=0.97,
            electricity_tariff_dzd_per_kwh=27.0,
            erd_efficiency=0.95,
        )

        self.assertGreater(result.without_erd.specific_energy_kwh_m3, 0)
        self.assertAlmostEqual(
            result.without_erd.energy_cost_dzd_per_m3,
            result.without_erd.specific_energy_kwh_m3 * 27.0,
        )
        self.assertLess(
            result.with_erd.specific_energy_kwh_m3,
            result.without_erd.specific_energy_kwh_m3,
        )
        self.assertGreater(result.energy_saving_percent, 0)
        with self.assertRaises(ValueError):
            compare_energy_scenarios(
                permeate_flow_m3_h=50,
                recovery_fraction=1,
                pump_pressure_bar=60,
                pump_efficiency=0.82,
                motor_efficiency=0.95,
                vfd_efficiency=0.97,
                electricity_tariff_dzd_per_kwh=27.0,
                erd_efficiency=0.95,
            )


class ProjectAndHydraulicsTests(unittest.TestCase):
    def test_risk_bands_and_sdi_thresholds(self):
        self.assertEqual(calculate_risk_score(2, 2).status, "green")
        self.assertEqual(calculate_risk_score(3, 3).status, "orange")
        self.assertEqual(calculate_risk_score(4, 5).status, "red")
        self.assertEqual(assess_sdi15(3).status, "green")
        self.assertEqual(assess_sdi15(4).status, "orange")
        self.assertEqual(assess_sdi15(6).status, "red")
        with self.assertRaises(ValueError):
            calculate_risk_score(0, 2)

    def test_evm_delay_and_overrun_affect_indices_forecast_and_curves(self):
        common = {
            "planned_value": 500_000,
            "earned_value": 450_000,
            "actual_cost": 520_000,
            "budget_at_completion": 1_000_000,
            "project_start": date(2026, 1, 1),
            "baseline_duration_days": 365,
        }
        baseline = simulate_evm(**common, delay_days=0, overrun_cost=0)
        scenario = simulate_evm(**common, delay_days=30, overrun_cost=50_000)

        self.assertLess(scenario.spi, baseline.spi)
        self.assertLess(scenario.cpi, baseline.cpi)
        self.assertGreater(scenario.eac, baseline.eac)
        self.assertGreater(scenario.projected_finish, baseline.projected_finish)
        self.assertEqual(scenario.points[-1].earned_value, 1_000_000)
        self.assertEqual(scenario.points[-1].actual_cost, scenario.eac)

    def test_evm_zero_progress_has_no_division_by_zero_fallback(self):
        scenario = simulate_evm(
            planned_value=100,
            earned_value=0,
            actual_cost=100,
            budget_at_completion=1000,
            delay_days=0,
            overrun_cost=0,
            project_start=date(2026, 1, 1),
            baseline_duration_days=100,
        )

        self.assertEqual(scenario.spi, 0)
        self.assertEqual(scenario.cpi, 0)
        self.assertIsNone(scenario.eac)
        self.assertIsNone(scenario.projected_finish)

    def test_pipe_losses_and_dn_pn_recommendations(self):
        result = calculate_pipe_losses(
            flow_m3_h=50,
            length_m=100,
            internal_diameter_m=0.3,
            roughness_m=0.000045,
            minor_loss_coefficient=5,
            hazen_williams_c=140,
            design_pressure_bar=12,
            max_velocity_m_s=2,
        )

        self.assertGreater(result.total_loss_m, result.linear_loss_m)
        self.assertGreater(result.hazen_williams_loss_m, 0)
        self.assertEqual(result.recommended_pn_bar, 16)
        self.assertTrue(result.velocity_within_limit)
        self.assertTrue(result.pressure_within_range)
        with self.assertRaises(ValueError):
            calculate_pipe_losses(
                flow_m3_h=0,
                length_m=100,
                internal_diameter_m=0.3,
                roughness_m=0.000045,
                minor_loss_coefficient=5,
                hazen_williams_c=140,
                design_pressure_bar=12,
                max_velocity_m_s=2,
            )

    def test_pdf_report_contains_a_pdf_header_and_supports_colored_chart(self):
        data = build_pdf_report(
            title="Essai hydraulique",
            rows=(("Vitesse", "1,2", "m/s", "green"),),
            notes=("Résultat indicatif.",),
            chart_series=(ChartSeries("PV", (0.0, 1.0)),),
        )

        self.assertTrue(data.startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
