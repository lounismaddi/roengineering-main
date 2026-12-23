import smtplib
from unittest.mock import patch

from django.core.cache import cache
from django.test import Client, SimpleTestCase, override_settings
from django.urls import reverse

from config.company import COMPANY_CONTACT

SMTP_SETTINGS = {
    "CONTACT_FORM_ENABLED": True,
    "EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
    "EMAIL_HOST": "smtp.example.test",
    "EMAIL_PORT": 587,
    "EMAIL_HOST_USER": "smtp-user",
    "EMAIL_HOST_PASSWORD": "smtp-password",
    "EMAIL_USE_TLS": True,
    "EMAIL_USE_SSL": False,
    "DEFAULT_FROM_EMAIL": "site@example.test",
}


class ContactPageTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def valid_data(self):
        return {
            "name": "Samira Test",
            "email": "samira@example.test",
            "phone": "",
            "project_type": "Étude de faisabilité",
            "permeate_flow_m3h": "50",
            "message": "Demande d'informations pour un projet RO.",
        }

    def test_contact_page_shows_public_details_and_disabled_form(self):
        response = self.client.get(reverse("pages:contact"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode().count("<h1"), 1)
        self.assertContains(response, "Le formulaire n'est pas encore en service")
        self.assertContains(
            response, f"mailto:{COMPANY_CONTACT['email']}", html=False
        )
        self.assertContains(
            response, f"tel:{COMPANY_CONTACT['phone_href']}", html=False
        )
        self.assertContains(response, COMPANY_CONTACT["address"])
        self.assertContains(response, COMPANY_CONTACT["hours"])
        self.assertContains(response, 'name="csrfmiddlewaretoken"', html=False)
        self.assertContains(response, "<button", html=False)
        self.assertContains(response, "disabled", html=False)
        self.assertContains(response, "Facebook")
        self.assertTemplateUsed(response, "pages/contact.html")

    @patch("pages.views.EmailMessage.send")
    def test_post_is_blocked_server_side_while_form_is_disabled(self, send):
        response = self.client.post(reverse("pages:contact"), self.valid_data())

        self.assertEqual(response.status_code, 503)
        self.assertContains(response, "Le formulaire n'est pas encore en service", status_code=503)
        send.assert_not_called()

    @override_settings(**{**SMTP_SETTINGS, "EMAIL_HOST": ""})
    @patch("pages.views.EmailMessage.send")
    def test_form_remains_disabled_if_smtp_configuration_is_incomplete(self, send):
        response = self.client.post(reverse("pages:contact"), self.valid_data())

        self.assertEqual(response.status_code, 503)
        send.assert_not_called()

    @override_settings(**SMTP_SETTINGS)
    @patch("pages.views.EmailMessage")
    def test_valid_request_is_sent_to_configured_contact_address(self, email_message):
        email_message.return_value.send.return_value = 1
        response = self.client.post(reverse("pages:contact"), self.valid_data())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Votre demande a bien été envoyée.")
        self.assertTrue(response.context["form"].is_bound)
        email_message.assert_called_once()
        email_args = email_message.call_args.kwargs
        self.assertEqual(email_args["to"], [COMPANY_CONTACT["email"]])
        self.assertEqual(email_args["reply_to"], ["samira@example.test"])
        self.assertIn("50 m³/h", email_args["body"])
        email_message.return_value.send.assert_called_once_with(fail_silently=False)

    @override_settings(**SMTP_SETTINGS)
    @patch("pages.views.EmailMessage.send", return_value=0)
    def test_zero_smtp_send_result_does_not_show_success(self, send):
        with self.assertLogs("pages.views", level="ERROR"):
            response = self.client.post(reverse("pages:contact"), self.valid_data())

        self.assertEqual(response.status_code, 502)
        self.assertNotContains(
            response, "Votre demande a bien été envoyée.", status_code=502
        )
        self.assertContains(response, "été confirmé", status_code=502)
        send.assert_called_once()

    @override_settings(**SMTP_SETTINGS)
    @patch(
        "pages.views.EmailMessage.send",
        side_effect=smtplib.SMTPException("SMTP unavailable"),
    )
    def test_smtp_error_does_not_show_success(self, send):
        with self.assertLogs("pages.views", level="ERROR"):
            response = self.client.post(reverse("pages:contact"), self.valid_data())

        self.assertEqual(response.status_code, 502)
        self.assertNotContains(
            response, "Votre demande a bien été envoyée.", status_code=502
        )
        self.assertContains(response, "transmise", status_code=502)
        send.assert_called_once()

    @override_settings(**SMTP_SETTINGS)
    @patch("pages.views.EmailMessage.send")
    def test_invalid_input_and_honeypot_are_not_sent(self, send):
        invalid_data = self.valid_data()
        invalid_data["email"] = "not-an-email"
        response = self.client.post(reverse("pages:contact"), invalid_data)

        self.assertEqual(response.status_code, 400)
        send.assert_not_called()

        spam_data = self.valid_data()
        spam_data["website"] = "https://spam.example.test"
        response = self.client.post(reverse("pages:contact"), spam_data)

        self.assertEqual(response.status_code, 400)
        self.assertContains(
            response, "La demande n’a pas pu être traitée.", status_code=400
        )
        send.assert_not_called()

    @override_settings(**SMTP_SETTINGS)
    @patch("pages.views.EmailMessage.send", return_value=1)
    def test_rate_limit_blocks_sixth_valid_send_per_client(self, send):
        responses = [
            self.client.post(reverse("pages:contact"), self.valid_data())
            for _ in range(6)
        ]

        self.assertEqual([response.status_code for response in responses], [200] * 5 + [429])
        self.assertContains(
            responses[-1],
            "La limite d’envoi est atteinte",
            status_code=429,
        )
        self.assertEqual(send.call_count, 5)

    @override_settings(**SMTP_SETTINGS)
    @patch("pages.views.EmailMessage.send")
    def test_csrf_middleware_rejects_submission_without_token(self, send):
        csrf_client = Client(enforce_csrf_checks=True)

        response = csrf_client.post(reverse("pages:contact"), self.valid_data())

        self.assertEqual(response.status_code, 403)
        send.assert_not_called()
