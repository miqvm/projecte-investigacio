from datetime import date, datetime, timezone
from io import StringIO
from pathlib import Path
from unittest import mock

from django.apps import apps
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse, reverse_lazy

from items.models import BibliographicResource, ConsultationDate, DirectSource
from items.tests import ReadOnlyPageMixin
from main.agent_db import PRIVATE_MODELS, SHARED_MODELS, is_disposable
from main.templatetags.dates import approximate_date, full_date
from main.views import SECTIONS
from people.models import (
    BibliographicResourceAuthor,
    Collective,
    Contact,
    DirectSourceAuthor,
)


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


class HomeTests(ReadOnlyPageMixin, TestCase):
    url = reverse_lazy("home")

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("reader", password="x")

    def setUp(self):
        self.client.force_login(self.user)

    def totals(self):
        sections = self.client.get(self.url).context["sections"]
        return [section["total"] for section in sections]

    def test_shows_totals(self):
        self.assertEqual(self.totals(), [0, 0, 0, 0, 0])
        DirectSource.objects.create(title="Cartell")
        DirectSource.objects.create(title="Mural")
        Collective.objects.create(name="Taller")
        self.assertEqual(self.totals(), [2, 0, 0, 0, 1])

    def test_links_to_every_section(self):
        response = self.client.get(self.url)
        for section in response.context["sections"]:
            with self.subTest(section=section["title"]):
                self.assertContains(response, f'<li><a href="{section["url"]}">')
                self.assertEqual(self.client.get(section["url"]).status_code, 200)


class SearchTests(ReadOnlyPageMixin, TestCase):
    url = reverse_lazy("search")

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("reader", password="x")
        cls.source = DirectSource.objects.create(title="Cartell de Can Roca")
        cls.source.consultation_dates.add(
            ConsultationDate.objects.create(
                date=datetime(2023, 5, 2, 10, tzinfo=timezone.utc), notes="Tornar-hi"
            )
        )
        cls.records = [
            cls.source,
            BibliographicResource.objects.create(title="Els Roca"),
            DirectSourceAuthor.objects.create(name="Joan", surnames="Roca"),
            BibliographicResourceAuthor.objects.create(name="Anna", surnames="Roca"),
            Collective.objects.create(name="Taller Roca"),
        ]
        Contact.objects.create(name="Persona", surnames="Roca", pending_arrange=True)

    def setUp(self):
        self.client.force_login(self.user)

    def search(self, q):
        response = self.client.get(self.url, {"q": q})
        self.assertEqual(response.status_code, 200)
        return response

    def test_finds_records_of_every_section(self):
        response = self.search("roca")
        found = [list(section["records"]) for section in response.context["results"]]
        self.assertEqual(found, [[record] for record in self.records])
        for record in self.records:
            url = reverse(f"{record._meta.model_name}-detail", args=[record.pk])
            self.assertContains(response, url)

    def test_private_models_are_never_searched(self):
        self.assertNotContains(self.search("roca"), "Persona")
        self.assertContains(self.search("Persona"), "No s'ha trobat res")
        for section in SECTIONS:
            self.assertNotIn(section.model._meta.label, PRIVATE_MODELS)
            for field in section.search_fields:
                self.assertNotIn("contact", field)

    def test_leaves_out_sections_without_results(self):
        results = self.search("tornar-hi").context["results"]
        self.assertEqual([section["title"] for section in results], ["Fonts directes"])

    def test_long_results_link_to_the_whole_list(self):
        for number in range(6):
            DirectSource.objects.create(title=f"Fullet & cartell {number}")
        response = self.search("fullet &")
        self.assertEqual(len(response.context["results"][0]["records"]), 5)
        self.assertContains(response, f'{reverse("directsource-list")}?q=fullet%20%26"')
        self.assertContains(response, "Mostra els 6 resultats")

    def test_without_words_shows_only_the_form(self):
        for q in ("", "   "):
            response = self.search(q)
            self.assertEqual(response.context["results"], [])
            self.assertNotContains(response, "No s'ha trobat res")

    def test_too_long_search_explains_the_error(self):
        self.assertContains(self.search("a" * 201), "errorlist")


class NotFoundTests(TestCase):
    def test_page_in_catalan(self):
        response = self.client.get("/no-existeix/")
        self.assertContains(
            response, "No s'ha trobat la pàgina", status_code=404, html=False
        )
        self.assertNotContains(response, "Fonts directes", status_code=404)
        self.client.force_login(
            get_user_model().objects.create_user("reader", password="x")
        )
        self.assertContains(
            self.client.get("/no-existeix/"), "Fonts directes", status_code=404
        )
