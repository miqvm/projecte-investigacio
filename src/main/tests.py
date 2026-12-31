from datetime import date
from io import StringIO
from pathlib import Path
from unittest import mock

from django.apps import apps
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from main.agent_db import PRIVATE_MODELS, SHARED_MODELS, is_disposable
from main.templatetags.dates import approximate_date, full_date


def project_models():
    """Return the models defined in this repository, not in installed packages."""
    return [
        model
        for config in apps.get_app_configs()
        if Path(config.path).is_relative_to(settings.BASE_DIR)
        for model in config.get_models()
    ]


class AdminPagesTests(TestCase):
    """Every admin page opens, with the sample data loaded."""

    @classmethod
    def setUpTestData(cls):
        call_command("populate_db", stdout=StringIO())
        cls.user = get_user_model().objects.create_superuser("admin", password="x")

    def setUp(self):
        self.client.force_login(self.user)

    def assert_pages_open(self, page, args=lambda model: []):
        for model in project_models():
            with self.subTest(model=model._meta.label):
                self.assertIn(model, admin.site._registry)
                name = f"admin:{model._meta.app_label}_{model._meta.model_name}_{page}"
                response = self.client.get(reverse(name, args=args(model)))
                self.assertEqual(response.status_code, 200)

    def test_list_pages(self):
        self.assert_pages_open("changelist")

    def test_add_pages(self):
        self.assert_pages_open("add")

    def test_change_pages(self):
        self.assert_pages_open("change", lambda model: [model.objects.first().pk])

    def test_search(self):
        for model, model_admin in admin.site._registry.items():
            if model in project_models() and model_admin.search_fields:
                with self.subTest(model=model._meta.label):
                    name = (
                        f"admin:{model._meta.app_label}_"
                        f"{model._meta.model_name}_changelist"
                    )
                    response = self.client.get(reverse(name), {"q": "a"})
                    self.assertEqual(response.status_code, 200)


class AccessTests(TestCase):
    def test_home_redirects_to_sources(self):
        self.assertRedirects(
            self.client.get("/"), reverse("directsource-list"), target_status_code=302
        )

    def test_admin_requires_login(self):
        response = self.client.get(reverse("admin:people_contact_changelist"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("admin:login"), response.url)


class DataSafetyTests(TestCase):
    def test_every_model_is_shared_or_private(self):
        labels = sorted(model._meta.label for model in project_models())
        self.assertEqual(labels, sorted(SHARED_MODELS + PRIVATE_MODELS))

    def test_populate_db_refuses_other_databases(self):
        with mock.patch(
            "main.management.commands.populate_db.is_disposable", return_value=False
        ):
            with self.assertRaises(CommandError):
                call_command("populate_db", reset=True)

    def test_only_agent_and_test_databases_are_disposable(self):
        for name, expected in [
            ("investigacio_agent", True),
            ("test_anything", True),
            ("investigacio", False),
            ("user$investigacio", False),
        ]:
            with self.subTest(name=name):
                connection = mock.Mock(settings_dict={"NAME": name})
                self.assertIs(is_disposable(connection), expected)


class ApproximateDateTests(SimpleTestCase):
    def test_shows_only_what_is_known(self):
        for value, expected in [
            (None, ""),
            (date(1976, 1, 1), "1976"),
            (date(1976, 4, 1), "abril de 1976"),
            (date(1976, 1, 2), "2 de gener de 1976"),
            (date(1976, 4, 23), "23 d'abril de 1976"),
        ]:
            with self.subTest(value=value):
                self.assertEqual(approximate_date(value), expected)

    def test_full_date_always_shows_the_day(self):
        self.assertEqual(full_date(date(2023, 1, 1)), "1 de gener de 2023")
        self.assertEqual(full_date(date(2023, 10, 1)), "1 d'octubre de 2023")


class StaticFilesTests(SimpleTestCase):
    def test_live_site_gets_the_current_stylesheet(self):
        """collectstatic skips files changed within the same second."""
        source = settings.BASE_DIR / "main/static/main/site.css"
        collected = Path(settings.STATIC_ROOT) / "main/site.css"
        self.assertEqual(
            collected.read_text(),
            source.read_text(),
            "Run touch on the stylesheet and then collectstatic.",
        )
