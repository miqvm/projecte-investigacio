from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from items.models import (
    BibliographicResource,
    Category,
    DirectSource,
    Image,
    KeyWord,
    Location,
    Material,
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
