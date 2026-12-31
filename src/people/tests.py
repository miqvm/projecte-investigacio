from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse, reverse_lazy

from items.models import BibliographicResource, DirectSource
from items.tests import ReadOnlyPageMixin
from people.models import (
    BibliographicResourceAuthor,
    Collective,
    Contact,
    ContactTag,
    DirectSourceAuthor,
)


class PersonTests(TestCase):
    def test_fullname(self):
        self.assertEqual(DirectSourceAuthor(name="Marta").fullname, "Marta")
        author = DirectSourceAuthor(name="Marta", surnames="Puig Serra")
        self.assertEqual(author.fullname, "Marta Puig Serra")
        self.assertEqual(str(author), "Marta Puig Serra")


class AutocompleteTests(TestCase):
    EXPECTED = {
        "autocomplete-collective": "Marta",
        "autocomplete-contacttag": "Marta",
        "autocomplete-directsourceauthor": "Marta Puig",
        "autocomplete-bibliographicresourceauthor": "Marta Puig",
    }

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("user", password="x")
        for model in (Collective, ContactTag):
            model.objects.create(name="Marta")
            model.objects.create(name="Joan")
        for model in (DirectSourceAuthor, BibliographicResourceAuthor):
            model.objects.create(name="Marta", surnames="Puig")
            model.objects.create(name="Joan", surnames="Roca")

    def results(self, name):
        response = self.client.get(reverse(name), {"q": "mart"})
        return [result["text"] for result in response.json()["results"]]

    def test_finds_matches(self):
        self.client.force_login(self.user)
        for name, expected in self.EXPECTED.items():
            with self.subTest(name=name):
                self.assertEqual(self.results(name), [expected])

    def test_shows_nothing_without_login(self):
        for name in self.EXPECTED:
            with self.subTest(name=name):
                self.assertEqual(self.results(name), [])


class PeoplePageMixin(ReadOnlyPageMixin):
    """An invented collective with an author, a work and a book."""

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("reader", password="x")
        cls.collective = Collective.objects.create(
            name="Taller",
            description="Impressors <b>del barri</b>",
            start_date=date(1974, 1, 1),
            end_date=date(1980, 6, 1),
        )
        cls.author = DirectSourceAuthor.objects.create(name="Marta", surnames="Puig")
        cls.author.collectives.add(cls.collective)
        cls.writer = BibliographicResourceAuthor.objects.create(
            name="Anna", surnames="Ferrer"
        )
        cls.poster = DirectSource.objects.create(
            title="Cartell", date=date(1978, 5, 1), collective=cls.collective
        )
        cls.older = DirectSource.objects.create(title="Mural", date=date(1975, 1, 1))
        cls.poster.authors.add(cls.author)
        cls.older.authors.add(cls.author)
        cls.book = BibliographicResource.objects.create(title="Història")
        cls.book.authors.add(cls.writer)
        Contact.objects.create(name="Persona", surnames="Privada", pending_arrange=True)

    def setUp(self):
        self.client.force_login(self.user)

    def names(self, **params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return [str(record) for record in response.context["object_list"]]

    def assert_shows(self, *texts):
        response = self.client.get(self.url)
        for text in texts:
            with self.subTest(text=text):
                self.assertContains(response, text)
        for text in ("None", "Privada"):
            self.assertNotContains(response, text)


class DirectSourceAuthorListTests(PeoplePageMixin, TestCase):
    url = reverse_lazy("directsourceauthor-list")

    def test_shows_authors(self):
        self.assert_shows(
            "1 autor de fonts directes",
            "Marta Puig",
            "Taller",
            '<td class="number" data-label="Obres">2</td>',
            reverse("directsourceauthor-detail", args=[self.author.pk]),
        )

    def test_groups_stay_separate(self):
        self.assertEqual(self.names(), ["Marta Puig"])
        self.assertEqual(self.names(q="Anna"), [])

    def test_search_filter_and_order(self):
        other = DirectSourceAuthor.objects.create(name="Zoe", surnames="Abat")
        DirectSourceAuthor.objects.create(name="Nil")
        self.assertEqual(self.names(), ["Marta Puig", "Nil", "Zoe Abat"])
        self.assertEqual(self.names(sort="surnames"), ["Zoe Abat", "Marta Puig", "Nil"])
        self.assertEqual(self.names(sort="-works")[0], "Marta Puig")
        self.assertEqual(self.names(q="puig taller"), ["Marta Puig"])
        self.assertEqual(self.names(collective=self.collective.pk), ["Marta Puig"])
        self.assertEqual(self.names(q="abat"), [str(other)])

    def test_empty_database(self):
        DirectSourceAuthor.objects.all().delete()
        self.assert_shows("Encara no hi ha cap autor de fonts directes.")


class BibliographicResourceAuthorListTests(PeoplePageMixin, TestCase):
    url = reverse_lazy("bibliographicresourceauthor-list")

    def test_shows_authors(self):
        self.assert_shows(
            "1 autor de bibliografia",
            "Anna Ferrer",
            '<td class="number" data-label="Recursos">1</td>',
            reverse("bibliographicresourceauthor-detail", args=[self.writer.pk]),
        )

    def test_groups_stay_separate(self):
        self.assertEqual(self.names(), ["Anna Ferrer"])
        self.assertEqual(self.names(q="Marta"), [])

    def test_has_no_empty_filters(self):
        self.assertNotContains(self.client.get(self.url), "<details")

    def test_empty_database(self):
        BibliographicResourceAuthor.objects.all().delete()
        self.assert_shows("Encara no hi ha cap autor de bibliografia.")


class CollectiveListTests(PeoplePageMixin, TestCase):
    url = reverse_lazy("collective-list")

    def test_shows_collectives(self):
        self.assert_shows(
            "Taller",
            "1974",
            "juny de 1980",
            "Marta Puig",
            '<td class="number" data-label="Obres">1</td>',
            reverse("collective-detail", args=[self.collective.pk]),
        )

    def test_counts_works_once_with_several_authors(self):
        for name in ("Nil", "Zoe"):
            DirectSourceAuthor.objects.create(name=name).collectives.add(
                self.collective
            )
        self.assert_shows('<td class="number" data-label="Obres">1</td>')
        self.assertEqual(self.names(q="taller"), ["Taller"])

    def test_search_and_order(self):
        Collective.objects.create(name="Assemblea")
        self.assertEqual(self.names(), ["Assemblea", "Taller"])
        self.assertEqual(self.names(sort="start"), ["Taller", "Assemblea"])
        self.assertEqual(self.names(sort="-works"), ["Taller", "Assemblea"])
        self.assertEqual(self.names(q="impressors marta"), ["Taller"])

    def test_empty_database(self):
        Collective.objects.all().delete()
        self.assert_shows("Encara no hi ha cap col·lectiu d&#x27;autors.")


class DetailPageMixin(PeoplePageMixin):
    """Needs `record_name`, the attribute with the record of the page."""

    @property
    def record(self):
        return getattr(self, self.record_name)

    @property
    def model_name(self):
        return self.record._meta.model_name

    @property
    def url(self):
        return reverse(f"{self.model_name}-detail", args=[self.record.pk])

    def test_unknown_record(self):
        url = reverse(f"{self.model_name}-detail", args=[self.record.pk + 1])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_empty_fields_are_left_out(self):
        empty = type(self.record).objects.create(name="Nil")
        response = self.client.get(
            reverse(f"{self.model_name}-detail", args=[empty.pk])
        )
        self.assertContains(response, "Nil")
        for text in ("<dt>", "<h2>", "None"):
            self.assertNotContains(response, text)

    def test_only_editors_get_the_edit_link(self):
        edit_url = reverse(
            f"admin:people_{self.model_name}_change", args=[self.record.pk]
        )
        self.assertNotContains(self.client.get(self.url), edit_url)
        self.client.force_login(
            get_user_model().objects.create_superuser("editor", password="x")
        )
        self.assertContains(self.client.get(self.url), edit_url)


class DirectSourceAuthorDetailTests(DetailPageMixin, TestCase):
    record_name = "author"

    def test_shows_every_field(self):
        DirectSourceAuthor.objects.filter(pk=self.author.pk).update(
            birth_date=date(1950, 1, 1), death_date=date(2001, 3, 4)
        )
        self.assert_shows(
            "Marta Puig",
            "<dd>1950</dd>",
            "4 de març de 2001",
            reverse("collective-detail", args=[self.collective.pk]),
            reverse("directsource-detail", args=[self.poster.pk]),
        )

    def test_works_are_in_chronological_order(self):
        text = self.client.get(self.url).content.decode()
        self.assertLess(text.index("Mural"), text.index("Cartell"))


class BibliographicResourceAuthorDetailTests(DetailPageMixin, TestCase):
    record_name = "writer"

    def test_shows_resources(self):
        self.assert_shows(
            "Anna Ferrer",
            reverse("bibliographicresource-detail", args=[self.book.pk]),
        )


class CollectiveDetailTests(DetailPageMixin, TestCase):
    record_name = "collective"

    def test_shows_every_field(self):
        self.assert_shows(
            "Taller",
            "<dd>1974</dd>",
            "<dd>juny de 1980</dd>",
            "Impressors &lt;b&gt;del barri&lt;/b&gt;",
            reverse("directsourceauthor-detail", args=[self.author.pk]),
            reverse("directsource-detail", args=[self.poster.pk]),
        )


class LinksFromWorksTests(PeoplePageMixin, TestCase):
    @property
    def url(self):
        return reverse("directsource-detail", args=[self.poster.pk])

    def test_source_links_to_people(self):
        self.assert_shows(
            reverse("directsourceauthor-detail", args=[self.author.pk]),
            reverse("collective-detail", args=[self.collective.pk]),
        )

    def test_resource_links_to_its_author(self):
        self.assertContains(
            self.client.get(
                reverse("bibliographicresource-detail", args=[self.book.pk])
            ),
            reverse("bibliographicresourceauthor-detail", args=[self.writer.pk]),
        )
