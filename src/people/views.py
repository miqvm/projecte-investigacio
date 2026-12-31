from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, F, Prefetch
from django.views.generic import DetailView

from items.models import BibliographicResource, DirectSource
from items.views import (
    RESOURCE_AUTHORS,
    SOURCE_AUTHORS,
    BasePublicationAutocomplete,
)
from main.views import SearchListView
from people.forms import (
    BibliographicResourceAuthorFilterForm,
    CollectiveFilterForm,
    DirectSourceAuthorFilterForm,
)
from people.models import (
    BibliographicResourceAuthor,
    DirectSourceAuthor,
    Collective,
    ContactTag,
)


class CollectiveAutocomplete(BasePublicationAutocomplete):
    model = Collective
    model_field_name = "name"


class ContactTagAutocomplete(BasePublicationAutocomplete):
    model = ContactTag
    model_field_name = "name"


class BibliographicResourceAuthorAutocomplete(BasePublicationAutocomplete):
    model = BibliographicResourceAuthor

    model_field_name = "name"

    def get_result_label(self, result):
        return result.fullname


class DirectSourceAuthorAutocomplete(BasePublicationAutocomplete):
    model = DirectSourceAuthor
    model_field_name = "name"

    def get_result_label(self, result):
        return result.fullname


# Works in chronological order, those without a date last.
SOURCES = Prefetch(
    "directsource_set",
    DirectSource.objects.prefetch_related(SOURCE_AUTHORS).order_by(
        F("date").asc(nulls_last=True), "title"
    ),
)
RESOURCES = Prefetch(
    "bibliographicresource_set",
    BibliographicResource.objects.prefetch_related(RESOURCE_AUTHORS).order_by(
        F("date").asc(nulls_last=True), "title"
    ),
)


class AuthorListView(SearchListView):
    orders = {
        "surnames": F("surnames").asc(nulls_last=True),
        "-works": F("works").desc(),
    }
    default_order = ["name", "surnames", "pk"]


class DirectSourceAuthorListView(AuthorListView):
    model = DirectSourceAuthor
    queryset = DirectSourceAuthor.objects.annotate(
        works=Count("directsource", distinct=True)
    ).prefetch_related("collectives")
    form_class = DirectSourceAuthorFilterForm
    filters = {"collective": "collectives"}
    search_fields = ["name", "surnames", "collectives__name"]
    verbose_name = "Autor de fonts directes"
    verbose_name_plural = "Autors de fonts directes"


class BibliographicResourceAuthorListView(AuthorListView):
    model = BibliographicResourceAuthor
    queryset = BibliographicResourceAuthor.objects.annotate(
        works=Count("bibliographicresource", distinct=True)
    )
    form_class = BibliographicResourceAuthorFilterForm
    search_fields = ["name", "surnames"]
    verbose_name = "Autor de bibliografia"
    verbose_name_plural = "Autors de bibliografia"


class CollectiveListView(SearchListView):
    model = Collective
    queryset = Collective.objects.annotate(
        works=Count("directsource", distinct=True)
    ).prefetch_related(
        Prefetch(
            "directsourceauthor_set",
            DirectSourceAuthor.objects.order_by("name", "surnames"),
        )
    )
    form_class = CollectiveFilterForm
    search_fields = [
        "name",
        "description",
        "directsourceauthor__name",
        "directsourceauthor__surnames",
    ]
    orders = {
        "start": F("start_date").asc(nulls_last=True),
        "-works": F("works").desc(),
    }
    default_order = ["name", "pk"]


class DirectSourceAuthorDetailView(LoginRequiredMixin, DetailView):
    queryset = DirectSourceAuthor.objects.prefetch_related("collectives", SOURCES)
    context_object_name = "author"


class BibliographicResourceAuthorDetailView(LoginRequiredMixin, DetailView):
    queryset = BibliographicResourceAuthor.objects.prefetch_related(RESOURCES)
    context_object_name = "author"


class CollectiveDetailView(LoginRequiredMixin, DetailView):
    queryset = Collective.objects.prefetch_related(
        Prefetch(
            "directsourceauthor_set",
            DirectSourceAuthor.objects.order_by("name", "surnames"),
        ),
        SOURCES,
    )
    context_object_name = "collective"
