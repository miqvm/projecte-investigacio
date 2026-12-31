from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from people.models import (
    BibliographicResourceAuthor,
    Collective,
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
