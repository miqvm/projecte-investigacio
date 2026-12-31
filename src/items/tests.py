from datetime import date, datetime, timezone

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from items.models import (
    BibliographicResource,
    Category,
    ConsultationDate,
    DirectSource,
    Image,
    KeyWord,
    Location,
    Material,
)
from people.models import (
    BibliographicResourceAuthor,
    Collective,
    Contact,
    DirectSourceAuthor,
)


class AutocompleteTests(TestCase):
    MODELS = {
        "autocomplete-category": (Category, "name"),
        "autocomplete-keyword": (KeyWord, "name"),
        "autocomplete-location": (Location, "name"),
        "autocomplete-material": (Material, "name"),
        "autocomplete-directsource": (DirectSource, "title"),
        "autocomplete-bibliographicresource": (BibliographicResource, "title"),
    }

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("user", password="x")
        for model, field in cls.MODELS.values():
            model.objects.create(**{field: "Mural del Raval"})
            model.objects.create(**{field: "Cartell"})

    def results(self, name):
        response = self.client.get(reverse(name), {"q": "raval"})
        return [result["text"] for result in response.json()["results"]]

    def test_finds_matches(self):
        self.client.force_login(self.user)
        for name in self.MODELS:
            with self.subTest(name=name):
                self.assertEqual(self.results(name), ["Mural del Raval"])

    def test_shows_nothing_without_login(self):
        for name in self.MODELS:
            with self.subTest(name=name):
                self.assertEqual(self.results(name), [])


class DirectSourceTests(TestCase):
    def test_survives_deleting_its_location_and_photo(self):
        location = Location.objects.create(name="Arxiu")
        photo = Image.objects.create(title="Foto", url="https://example.org/1.jpg")
        source = DirectSource.objects.create(
            title="Cartell", location=location, main_photo=photo
        )
        location.delete()
        photo.delete()
        source.refresh_from_db()
        self.assertIsNone(source.location)
        self.assertIsNone(source.main_photo)


class ReadOnlyPageMixin:
    """What every page outside the admin must fulfil. Needs `url`."""

    def test_requires_login(self):
        self.client.logout()
        self.assertRedirects(
            self.client.get(self.url), f"{reverse('admin:login')}?next={self.url}"
        )

    def test_is_read_only(self):
        for method in ("post", "put", "patch", "delete"):
            with self.subTest(method=method):
                self.assertEqual(
                    getattr(self.client, method)(self.url).status_code, 405
                )


class DirectSourceListTests(ReadOnlyPageMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("directsource-list")
        cls.user = get_user_model().objects.create_user("reader", password="x")
        cls.poster = DirectSource.objects.create(
            title="Cartell",
            date=date(1978, 5, 1),
            location=Location.objects.create(name="Arxiu"),
            collective=Collective.objects.create(name="Taller"),
            works_nature="o",
            critical_component=True,
            message_lecture="Crida a la vaga",
            main_photo=Image.objects.create(
                title="Foto", url="https://example.org/1.jpg"
            ),
        )
        cls.category = Category.objects.create(name="Gràfica")
        cls.material = Material.objects.create(name="Paper")
        cls.author = DirectSourceAuthor.objects.create(name="Marta", surnames="Puig")
        cls.poster.categories.add(cls.category, Category.objects.create(name="Grup"))
        cls.poster.materials.add(cls.material)
        cls.poster.authors.add(
            cls.author, DirectSourceAuthor.objects.create(name="Martí", surnames="Roca")
        )
        cls.mural = DirectSource.objects.create(
            title="Mural", date=date(1981, 6, 15), critical_component=False
        )
        cls.undated = DirectSource.objects.create(title="Adhesiu")

    def setUp(self):
        self.client.force_login(self.user)

    def titles(self, **params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return [source.title for source in response.context["object_list"]]

    def test_shows_sources(self):
        response = self.client.get(self.url)
        for text in ("Cartell", "maig de 1978", "Marta Puig", "Taller", "Arxiu"):
            self.assertContains(response, text)
        self.assertContains(
            response, 'href="https://example.org/1.jpg" target="_blank"', count=1
        )
        self.assertNotContains(response, "None")
        self.assertContains(response, '<td data-label="Autors"></td>', count=2)

    def test_empty_database(self):
        DirectSource.objects.all().delete()
        self.assertContains(
            self.client.get(self.url), "Encara no hi ha cap font directa."
        )

    def test_long_author_lists_are_shortened(self):
        for name in ("Nil", "Oriol", "Pau"):
            self.poster.authors.add(DirectSourceAuthor.objects.create(name=name))
        response = self.client.get(self.url)
        self.assertContains(response, "Marta Puig, Martí Roca, Nil i 2 més")

    def test_filters(self):
        for params in (
            {"category": self.category.pk},
            {"author": self.author.pk},
            {"collective": self.poster.collective_id},
            {"location": self.poster.location_id},
            {"material": self.material.pk},
            {"nature": "o"},
            {"critical": "yes"},
            {"year_from": 1978, "year_to": 1978},
        ):
            with self.subTest(params=params):
                self.assertEqual(self.titles(**params), ["Cartell"])
        self.assertEqual(self.titles(critical="no"), ["Mural"])
        self.assertEqual(self.titles(year_from=1979), ["Mural"])

    def test_wrong_filter_explains_the_error(self):
        response = self.client.get(self.url, {"year_from": "abc"})
        self.assertEqual(list(response.context["object_list"]), [])
        self.assertContains(response, "errorlist")
        self.assertContains(response, "Corregeix el camp marcat")
        self.assertNotContains(response, "Cap font directa coincideix")

    def test_search(self):
        for q in ("cart", "vaga", "marta puig", "taller arxiu", "mart", "paper"):
            with self.subTest(q=q):
                self.assertEqual(self.titles(q=q), ["Cartell"])
        self.assertEqual(self.titles(q="cartell mural"), [])

    def test_search_with_many_words(self):
        title = "Un cartell amb un títol tan llarg com el d'una exposició de barri"
        DirectSource.objects.create(title=title)
        self.assertEqual(self.titles(q=title), [title])

    def test_search_ignores_contacts(self):
        Contact.objects.create(name="Persona", surnames="Privada", pending_arrange=True)
        response = self.client.get(self.url, {"q": "Persona"})
        self.assertEqual(list(response.context["object_list"]), [])
        self.assertNotContains(response, "Privada")

    def test_order_leaves_undated_last(self):
        self.assertEqual(self.titles(), ["Adhesiu", "Cartell", "Mural"])
        self.assertEqual(self.titles(sort="date"), ["Cartell", "Mural", "Adhesiu"])
        self.assertEqual(self.titles(sort="-date"), ["Mural", "Cartell", "Adhesiu"])

    def test_pages_keep_the_search(self):
        for number in range(30):
            DirectSource.objects.create(title=f"Fullet {number:02}")
        response = self.client.get(self.url, {"q": "fullet", "sort": "date"})
        self.assertEqual(len(response.context["object_list"]), 25)
        self.assertContains(response, "?q=fullet&amp;sort=date&amp;page=2")
        self.assertEqual(len(self.titles(q="fullet", page=2)), 5)

    def test_more_sources_need_no_more_queries(self):
        with CaptureQueriesContext(connection) as before:
            self.client.get(self.url)
        for number in range(5):
            source = DirectSource.objects.create(
                title=f"Fullet {number}", location=self.poster.location
            )
            source.authors.add(self.author)
            source.categories.add(self.category)
        with self.assertNumQueries(len(before)):
            self.client.get(self.url)

    def test_titles_link_to_the_source_page(self):
        self.assertContains(
            self.client.get(self.url),
            reverse("directsource-detail", args=[self.poster.pk]),
        )


class DirectSourceDetailTests(ReadOnlyPageMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("reader", password="x")
        photo = Image.objects.create(title="Foto", url="https://example.org/1.jpg")
        cls.source = DirectSource.objects.create(
            title="Cartell",
            date=date(1978, 5, 1),
            location=Location.objects.create(name="Arxiu"),
            collective=Collective.objects.create(name="Taller"),
            works_nature="o",
            origin="Donació",
            thematic="Moviment obrer",
            critical_component=False,
            message_lecture="Primer <b>paràgraf</b>\n\nSegon paràgraf",
            main_photo=photo,
        )
        cls.source.aux_photos.add(
            photo, Image.objects.create(title="Detall", url="https://example.org/2.jpg")
        )
        cls.category = Category.objects.create(name="Gràfica")
        cls.source.categories.add(cls.category)
        cls.source.materials.add(Material.objects.create(name="Paper"))
        cls.source.authors.add(
            DirectSourceAuthor.objects.create(name="Marta", surnames="Puig")
        )
        cls.source.consultation_dates.add(
            ConsultationDate.objects.create(
                # Already 1 August in Catalonia.
                date=datetime(2023, 7, 31, 22, 30, tzinfo=timezone.utc),
                notes="Tornar-hi amb càmera",
            )
        )
        resource = BibliographicResource.objects.create(
            title="Història del cartell", date=date(2015, 1, 1)
        )
        resource.authors.add(
            BibliographicResourceAuthor.objects.create(name="Anna", surnames="Ferrer")
        )
        resource.direct_sources.add(cls.source)
        cls.url = reverse("directsource-detail", args=[cls.source.pk])

    def setUp(self):
        self.client.force_login(self.user)

    def test_unknown_source(self):
        url = reverse("directsource-detail", args=[self.source.pk + 1])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_shows_every_field(self):
        response = self.client.get(self.url)
        for text in (
            "Cartell",
            "maig de 1978",
            "Marta Puig",
            "Taller",
            "Original",
            "Paper",
            "Arxiu",
            "Donació",
            "Moviment obrer",
            "<dd>No</dd>",
            "Gràfica",
            "<p>Segon paràgraf</p>",
            "Història del cartell",
            "Anna Ferrer · 2015",
            "1 d&#x27;agost de 2023, 00:30",
            "Tornar-hi amb càmera",
        ):
            with self.subTest(text=text):
                self.assertContains(response, text)

    def test_text_is_escaped(self):
        self.assertContains(
            self.client.get(self.url), "Primer &lt;b&gt;paràgraf&lt;/b&gt;"
        )

    def test_shows_each_photo_once_in_a_new_window(self):
        response = self.client.get(self.url)
        for number in (1, 2):
            self.assertContains(
                response,
                f'href="https://example.org/{number}.jpg" target="_blank"',
                count=1,
            )

    def test_links_to_filtered_lists(self):
        list_url = reverse("directsource-list")
        self.assertContains(
            self.client.get(self.url), f"{list_url}?category={self.category.pk}"
        )

    def test_links_to_bibliography(self):
        resource = BibliographicResource.objects.get()
        self.assertContains(
            self.client.get(self.url),
            reverse("bibliographicresource-detail", args=[resource.pk]),
        )

    def test_empty_fields_are_left_out(self):
        source = DirectSource.objects.create(title="Adhesiu")
        response = self.client.get(reverse("directsource-detail", args=[source.pk]))
        self.assertContains(response, "Adhesiu")
        self.assertNotContains(response, "<dt>")
        self.assertNotContains(response, "<h2>")
        self.assertNotContains(response, "None")

    def test_only_editors_get_the_edit_link(self):
        edit_url = reverse("admin:items_directsource_change", args=[self.source.pk])
        self.assertNotContains(self.client.get(self.url), edit_url)
        self.client.force_login(
            get_user_model().objects.create_superuser("editor", password="x")
        )
        self.assertContains(self.client.get(self.url), edit_url)


class BibliographicResourceListTests(ReadOnlyPageMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("bibliographicresource-list")
        cls.user = get_user_model().objects.create_user("reader", password="x")
        cls.book = BibliographicResource.objects.create(
            title="Història del cartell",
            description="Catàleg d'una mostra",
            date=date(2015, 3, 1),
        )
        cls.author = BibliographicResourceAuthor.objects.create(
            name="Anna", surnames="Ferrer"
        )
        cls.category = Category.objects.create(name="Gràfica")
        cls.key_word = KeyWord.objects.create(name="Transició")
        cls.book.authors.add(cls.author)
        cls.book.categories.add(cls.category)
        cls.book.key_words.add(cls.key_word)
        BibliographicResource.objects.create(title="Assaig", date=date(1990, 1, 1))
        BibliographicResource.objects.create(title="Butlletí")

    def setUp(self):
        self.client.force_login(self.user)

    def titles(self, **params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return [resource.title for resource in response.context["object_list"]]

    def test_shows_resources(self):
        response = self.client.get(self.url)
        for text in (
            "3 recursos bibliogràfics",
            "març de 2015",
            "Anna Ferrer",
            "Gràfica",
            "Transició",
            reverse("bibliographicresource-detail", args=[self.book.pk]),
        ):
            with self.subTest(text=text):
                self.assertContains(response, text)
        self.assertNotContains(response, "None")

    def test_empty_database(self):
        BibliographicResource.objects.all().delete()
        self.assertContains(
            self.client.get(self.url), "Encara no hi ha cap recurs bibliogràfic."
        )

    def test_filters(self):
        for params in (
            {"category": self.category.pk},
            {"author": self.author.pk},
            {"key_word": self.key_word.pk},
            {"year_from": 2015, "year_to": 2015},
        ):
            with self.subTest(params=params):
                self.assertEqual(self.titles(**params), ["Història del cartell"])

    def test_search(self):
        for q in ("cartell", "catàleg", "anna ferrer", "transició gràfica"):
            with self.subTest(q=q):
                self.assertEqual(self.titles(q=q), ["Història del cartell"])
        self.assertEqual(self.titles(q="cartell assaig"), [])

    def test_order_leaves_undated_last(self):
        self.assertEqual(
            self.titles(sort="-date"), ["Història del cartell", "Assaig", "Butlletí"]
        )


class BibliographicResourceDetailTests(ReadOnlyPageMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("reader", password="x")
        cls.resource = BibliographicResource.objects.create(
            title="Història del cartell",
            description="Catàleg <i>breu</i>",
            date=date(2015, 1, 1),
        )
        cls.resource.authors.add(
            BibliographicResourceAuthor.objects.create(name="Anna", surnames="Ferrer")
        )
        cls.resource.categories.add(Category.objects.create(name="Gràfica"))
        cls.key_word = KeyWord.objects.create(name="Transició")
        cls.resource.key_words.add(cls.key_word)
        cls.source = DirectSource.objects.create(title="Mural", date=date(1978, 5, 1))
        cls.source.authors.add(DirectSourceAuthor.objects.create(name="Marta"))
        cls.resource.direct_sources.add(cls.source)
        cls.url = reverse("bibliographicresource-detail", args=[cls.resource.pk])

    def setUp(self):
        self.client.force_login(self.user)

    def test_unknown_resource(self):
        url = reverse("bibliographicresource-detail", args=[self.resource.pk + 1])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_shows_every_field(self):
        response = self.client.get(self.url)
        for text in (
            "Història del cartell",
            "<dd>2015</dd>",
            "Anna Ferrer",
            "Gràfica",
            "Transició",
            "Catàleg &lt;i&gt;breu&lt;/i&gt;",
            "Marta · maig de 1978",
        ):
            with self.subTest(text=text):
                self.assertContains(response, text)

    def test_links_to_sources_and_filtered_lists(self):
        response = self.client.get(self.url)
        self.assertContains(
            response, reverse("directsource-detail", args=[self.source.pk])
        )
        list_url = reverse("bibliographicresource-list")
        self.assertContains(response, f"{list_url}?key_word={self.key_word.pk}")

    def test_empty_fields_are_left_out(self):
        resource = BibliographicResource.objects.create(title="Butlletí")
        response = self.client.get(
            reverse("bibliographicresource-detail", args=[resource.pk])
        )
        self.assertContains(response, "Butlletí")
        for text in ("<dt>", "<h2>", "None"):
            self.assertNotContains(response, text)

    def test_only_editors_get_the_edit_link(self):
        edit_url = reverse(
            "admin:items_bibliographicresource_change", args=[self.resource.pk]
        )
        self.assertNotContains(self.client.get(self.url), edit_url)
        self.client.force_login(
            get_user_model().objects.create_superuser("editor", password="x")
        )
        self.assertContains(self.client.get(self.url), edit_url)
