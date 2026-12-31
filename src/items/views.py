from dal import autocomplete
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Prefetch
from django.views.generic import DetailView

from items.forms import BibliographicResourceFilterForm, DirectSourceFilterForm
from items.models import (
    BibliographicResource,
    Category,
    DirectSource,
    KeyWord,
    Location,
    Material,
)
from main.lists import SearchListView
from people.models import BibliographicResourceAuthor, DirectSourceAuthor


SOURCE_AUTHORS = Prefetch(
    "authors", DirectSourceAuthor.objects.order_by("name", "surnames")
)
RESOURCE_AUTHORS = Prefetch(
    "authors", BibliographicResourceAuthor.objects.order_by("name", "surnames")
)


class BasePublicationAutocomplete(autocomplete.Select2QuerySetView):
    model = None
    model_field_name = None

    def get_queryset(self):
        # Don't forget to filter out results depending on the visitor !
        if not self.request.user.is_authenticated:
            return self.model.objects.none()

        qs = self.model.objects.all()

        if self.q:
            qs = qs.filter(**{"{}__icontains".format(self.model_field_name): self.q})

        return qs.order_by(self.model_field_name)


class CategoryAutocomplete(BasePublicationAutocomplete):
    model = Category
    model_field_name = "name"


class KeyWordAutocomplete(BasePublicationAutocomplete):
    model = KeyWord
    model_field_name = "name"


class DirectSourceAutocomplete(BasePublicationAutocomplete):
    model = DirectSource
    model_field_name = "title"


class LocationAutocomplete(BasePublicationAutocomplete):
    model = Location
    model_field_name = "name"


class BibliographicResourceAutocomplete(BasePublicationAutocomplete):
    model = BibliographicResource
    model_field_name = "title"


class MaterialAutocomplete(BasePublicationAutocomplete):
    model = Material
    model_field_name = "name"


class DirectSourceListView(SearchListView):
    model = DirectSource
    queryset = DirectSource.objects.select_related(
        "location", "collective", "main_photo"
    ).prefetch_related("categories", SOURCE_AUTHORS)
    form_class = DirectSourceFilterForm
    filters = {
        "category": "categories",
        "author": "authors",
        "collective": "collective",
        "location": "location",
        "material": "materials",
        "nature": "works_nature",
        "critical": "critical_component",
        "year_from": "date__year__gte",
        "year_to": "date__year__lte",
    }
    search_fields = [
        "title",
        "origin",
        "thematic",
        "message_lecture",
        "location__name",
        "collective__name",
        "categories__name",
        "materials__name",
        "authors__name",
        "authors__surnames",
        "consultation_dates__notes",
    ]


class DirectSourceDetailView(LoginRequiredMixin, DetailView):
    queryset = DirectSource.objects.select_related(
        "location", "collective", "main_photo"
    ).prefetch_related(
        "categories",
        "materials",
        "aux_photos",
        "consultation_dates",
        SOURCE_AUTHORS,
        Prefetch(
            "bibliographicresource_set",
            BibliographicResource.objects.prefetch_related(RESOURCE_AUTHORS),
        ),
    )
    context_object_name = "source"

    def get_context_data(self, **kwargs):
        # The main photo is often among the auxiliary ones too: show it once.
        photos = [self.object.main_photo, *self.object.aux_photos.all()]
        return super().get_context_data(
            photos=list(dict.fromkeys(photo for photo in photos if photo)), **kwargs
        )


class BibliographicResourceListView(SearchListView):
    model = BibliographicResource
    queryset = BibliographicResource.objects.prefetch_related(
        "categories", "key_words", RESOURCE_AUTHORS
    )
    form_class = BibliographicResourceFilterForm
    filters = {
        "category": "categories",
        "author": "authors",
        "key_word": "key_words",
        "year_from": "date__year__gte",
        "year_to": "date__year__lte",
    }
    search_fields = [
        "title",
        "description",
        "categories__name",
        "key_words__name",
        "authors__name",
        "authors__surnames",
    ]


class BibliographicResourceDetailView(LoginRequiredMixin, DetailView):
    queryset = BibliographicResource.objects.prefetch_related(
        "categories",
        "key_words",
        RESOURCE_AUTHORS,
        Prefetch(
            "direct_sources", DirectSource.objects.prefetch_related(SOURCE_AUTHORS)
        ),
    )
    context_object_name = "resource"
