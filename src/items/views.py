from dal import autocomplete
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F, Prefetch, Q
from django.views.generic import DetailView, ListView

from items.forms import DirectSourceFilterForm
from items.models import (
    BibliographicResource,
    Category,
    DirectSource,
    KeyWord,
    Location,
    Material,
)
from people.models import BibliographicResourceAuthor, DirectSourceAuthor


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


class DirectSourceListView(LoginRequiredMixin, ListView):
    model = DirectSource
    paginate_by = 25

    # Fields of the filter form and the lookup each one applies.
    FILTERS = {
        "category": "categories",
        "author": "authors",
        "collective": "collective",
        "location": "location",
        "material": "materials",
        "nature": "works_nature",
        "year_from": "date__year__gte",
        "year_to": "date__year__lte",
    }
    SEARCH_FIELDS = [
        "title",
        "origin",
        "thematic",
        "message_lecture",
        "location__name",
        "collective__name",
        "categories__name",
        "authors__name",
        "authors__surnames",
    ]

    def get_queryset(self):
        self.form = DirectSourceFilterForm(self.request.GET)
        if not self.form.is_valid():
            return DirectSource.objects.none()
        data = self.form.cleaned_data

        sources = DirectSource.objects.select_related(
            "location", "collective", "main_photo"
        ).prefetch_related(
            "categories",
            Prefetch(
                "authors", DirectSourceAuthor.objects.order_by("name", "surnames")
            ),
        )
        for name, lookup in self.FILTERS.items():
            if data[name]:
                sources = sources.filter(**{lookup: data[name]})
        if data["critical"]:
            sources = sources.filter(critical_component=data["critical"] == "yes")

        # Every word must appear, each in any field. One query per word: MySQL
        # takes many seconds to plan a single query that joins them all.
        found = None
        for word in set(data["q"].split()):
            matches = Q()
            for field in self.SEARCH_FIELDS:
                matches |= Q(**{f"{field}__icontains": word})
            pks = set(DirectSource.objects.filter(matches).values_list("pk", flat=True))
            found = pks if found is None else found & pks
        if found is not None:
            sources = sources.filter(pk__in=found)

        date_order = {
            "date": [F("date").asc(nulls_last=True)],
            "-date": [F("date").desc(nulls_last=True)],
        }.get(data["sort"], [])
        return sources.order_by(*date_order, "title", "pk")

    def get_context_data(self, **kwargs):
        query = self.request.GET.copy()
        query.pop("page", None)
        return super().get_context_data(
            form=self.form,
            active_filters=sum(
                field.name in self.form.changed_data
                for field in self.form.filter_fields()
            ),
            filter_query=query.urlencode(),
            **kwargs,
        )


class DirectSourceDetailView(LoginRequiredMixin, DetailView):
    queryset = DirectSource.objects.select_related(
        "location", "collective", "main_photo"
    ).prefetch_related(
        "categories",
        "materials",
        "aux_photos",
        "consultation_dates",
        Prefetch("authors", DirectSourceAuthor.objects.order_by("name", "surnames")),
        Prefetch(
            "bibliographicresource_set__authors",
            BibliographicResourceAuthor.objects.order_by("name", "surnames"),
        ),
    )
    context_object_name = "source"

    def get_context_data(self, **kwargs):
        # The main photo is often among the auxiliary ones too: show it once.
        photos = [self.object.main_photo, *self.object.aux_photos.all()]
        return super().get_context_data(
            photos=list(dict.fromkeys(photo for photo in photos if photo)), **kwargs
        )
