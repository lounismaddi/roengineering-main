from decimal import Decimal

from django.conf import settings
from django.test import SimpleTestCase
from django.urls import reverse

from streamlit_pages.legacy import _build_ro_skid_figure
from .evm import calculate_evm
from .forms import EVMInputForm


class DeploymentSettingsTests(SimpleTestCase):
    def test_security_middleware_stack_keeps_django_middleware_and_whitenoise(self):
        middleware = settings.MIDDLEWARE

        self.assertIn("whitenoise.middleware.WhiteNoiseMiddleware", middleware)
        self.assertIn("django.middleware.csrf.CsrfViewMiddleware", middleware)
        self.assertIn("django.contrib.sessions.middleware.SessionMiddleware", middleware)
        self.assertIn("django.contrib.auth.middleware.AuthenticationMiddleware", middleware)
        self.assertLess(
            middleware.index("django.contrib.sessions.middleware.SessionMiddleware"),
            middleware.index("django.contrib.auth.middleware.AuthenticationMiddleware"),
        )

    def test_static_files_use_absolute_urls_and_whitenoise_manifest_storage(self):
        self.assertEqual(settings.STATIC_URL, "/static/")
        self.assertEqual(
            settings.STORAGES["staticfiles"]["BACKEND"],
            "whitenoise.storage.CompressedManifestStaticFilesStorage",
        )


class RO3DSimulationTests(SimpleTestCase):
    def test_skid_model_displays_the_selected_number_of_membrane_vessels(self):
        figure = _build_ro_skid_figure(4)

        vessels = [
            trace
            for trace in figure.data
            if trace.name and trace.name.startswith("Tube membranaire ")
        ]
        self.assertEqual(len(vessels), 4)
        self.assertTrue(all(trace.type == "mesh3d" for trace in vessels))
        self.assertEqual(
            figure.layout.title.text,
            "Unité compacte d’osmose inverse · maquette 3D",
        )

    def test_skid_model_rejects_vessel_counts_outside_its_visual_range(self):
        with self.assertRaises(ValueError):
            _build_ro_skid_figure(0)
        with self.assertRaises(ValueError):
            _build_ro_skid_figure(7)


class HomePageTests(SimpleTestCase):
    def test_home_page_renders_in_french_with_a_single_main_heading(self):
        response = self.client.get(reverse("pages:home"))
        content = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<html lang="fr">', html=False)
        self.assertEqual(content.count("<h1"), 1)
        self.assertContains(response, "Six phases, un pilotage continu.")
        self.assertContains(response, "contact@alluromz.com")
        self.assertContains(response, "/contact/")
        self.assertTemplateUsed(response, "pages/home.html")

    def test_header_uses_the_local_alluro_logo_asset(self):
        response = self.client.get(reverse("pages:home"))

        self.assertContains(response, "/static/img/logo-alluro.")
        self.assertContains(response, 'alt="Alluro Hydraulics Engineering"', html=False)

    def test_header_links_to_the_streamlit_application_in_a_new_tab(self):
        response = self.client.get(reverse("pages:home"))

        self.assertContains(
            response,
            '<a href="https://roengineering-main-hthwkk9whnaneglbyapph8v.streamlit.app/" '
            'target="_blank" rel="noopener noreferrer" '
            'aria-label="Notre application (ouvre un nouvel onglet)">Notre application</a>',
            html=False,
        )


class ServicesPageTests(SimpleTestCase):
    def test_services_page_lists_six_phases_and_marks_domains_to_confirm(self):
        response = self.client.get(reverse("pages:services"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode().count("<h1"), 1)
        self.assertContains(response, "Faisabilité")
        self.assertContains(response, "Conception")
        self.assertContains(response, "Achats")
        self.assertContains(response, "Réalisation")
        self.assertContains(response, "Mise en service")
        self.assertContains(response, "Exploitation")
        self.assertContains(response, "À confirmer")
        self.assertContains(response, "Gestion de projet transversale")
        self.assertTemplateUsed(response, "pages/services.html")


class OsmosisPageTests(SimpleTestCase):
    def test_osmosis_page_explains_the_process_and_both_output_streams(self):
        response = self.client.get(reverse("pages:osmosis"))
        content = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(content.count("<h1"), 1)
        self.assertContains(response, "Eau d’alimentation")
        self.assertContains(response, "Prétraitement")
        self.assertContains(response, "Pompe haute pression")
        self.assertContains(response, "Perméat")
        self.assertContains(response, "Concentrat")
        self.assertContains(response, "SDI")
        self.assertContains(response, "logiciel actuel du fabricant")
        self.assertTemplateUsed(response, "pages/osmosis.html")


class AboutPageTests(SimpleTestCase):
    def test_about_page_uses_only_confirmed_company_information(self):
        response = self.client.get(reverse("pages:about"))
        content = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(content.count("<h1"), 1)
        self.assertContains(
            response,
            "Spécialisation déclarée : dessalement et traitement de l’eau par osmose inverse.",
        )
        self.assertContains(response, "raison sociale officielle")
        self.assertContains(response, "Références et qualifications")
        self.assertContains(response, "À propos</a>")
        self.assertTemplateUsed(response, "pages/about.html")


class EVMCalculationTests(SimpleTestCase):
    def test_evm_calculates_indices_variances_and_configured_statuses(self):
        metrics = calculate_evm(
            planned_value=Decimal("100"),
            earned_value=Decimal("80"),
            actual_cost=Decimal("100"),
            warning_threshold=Decimal("0.8"),
            target_threshold=Decimal("1"),
        )

        self.assertEqual(metrics.spi, Decimal("0.8"))
        self.assertEqual(metrics.cpi, Decimal("0.8"))
        self.assertEqual(metrics.schedule_variance, Decimal("-20"))
        self.assertEqual(metrics.cost_variance, Decimal("-20"))
        self.assertEqual(metrics.spi_status, "orange")
        self.assertEqual(metrics.cpi_status, "orange")

        out_of_range_metrics = calculate_evm(
            planned_value=Decimal("100"),
            earned_value=Decimal("50"),
            actual_cost=Decimal("100"),
            warning_threshold=Decimal("0.8"),
            target_threshold=Decimal("1"),
        )
        self.assertEqual(out_of_range_metrics.spi_status, "red")

        favorable_metrics = calculate_evm(
            planned_value=Decimal("100"),
            earned_value=Decimal("110"),
            actual_cost=Decimal("100"),
            warning_threshold=Decimal("0.8"),
            target_threshold=Decimal("1"),
        )
        self.assertEqual(favorable_metrics.spi_status, "green")

    def test_evm_rejects_nonpositive_denominators_and_unordered_thresholds(self):
        with self.assertRaises(ValueError):
            calculate_evm(
                planned_value=Decimal("0"),
                earned_value=Decimal("80"),
                actual_cost=Decimal("100"),
                warning_threshold=Decimal("0.8"),
                target_threshold=Decimal("1"),
            )

        with self.assertRaises(ValueError):
            calculate_evm(
                planned_value=Decimal("100"),
                earned_value=Decimal("80"),
                actual_cost=Decimal("100"),
                warning_threshold=Decimal("1"),
                target_threshold=Decimal("1"),
            )

    def test_evm_form_requires_project_defined_threshold_order(self):
        form = EVMInputForm(
            {
                "planned_value": "100",
                "earned_value": "80",
                "actual_cost": "90",
                "cost_unit": "DZD",
                "warning_threshold": "1",
                "target_threshold": "0.9",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("target_threshold", form.errors)


class EVMAndMethodologyPageTests(SimpleTestCase):
    def test_evm_dashboard_renders_results_and_preserves_input_thresholds(self):
        response = self.client.post(
            reverse("pages:evm"),
            {
                "planned_value": "100",
                "earned_value": "80",
                "actual_cost": "100",
                "cost_unit": "EUR",
                "warning_threshold": "0.8",
                "target_threshold": "1",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "SPI · performance délai")
        self.assertContains(response, "CPI · performance coût")
        self.assertContains(response, "Orange · vigilance")
        self.assertContains(response, "0,800")
        self.assertContains(response, "DZD")
        self.assertContains(response, "méthode de suivi des risques")
        self.assertEqual(response.context["metrics"].schedule_variance, Decimal("-20"))
        self.assertEqual(response.context["cost_unit"], "DZD")

    def test_methodology_page_documents_real_architecture_and_limits(self):
        response = self.client.get(reverse("pages:methodology"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "ne les exécute pas comme du code")
        self.assertContains(response, "pas un orchestrateur logiciel")
        self.assertContains(response, "passage en sel ou en bore")
        self.assertContains(response, "analyses-de-risques.md")
