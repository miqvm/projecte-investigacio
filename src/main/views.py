from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse
from django.views.generic import TemplateView

from items.views import BibliographicResourceListView, DirectSourceListView
from main.forms import QueryForm
from people.views import (
    BibliographicResourceAuthorListView,
    CollectiveListView,
    DirectSourceAuthorListView,
)

# The lists on the home page and in the general search. Contacts are personal
# data and must never be here.
SECTIONS = [
    DirectSourceListView,
    BibliographicResourceListView,
    DirectSourceAuthorListView,
    BibliographicResourceAuthorListView,
    CollectiveListView,
]


def section_context(section):
    model_name = section.model._meta.model_name
    return {
        "title": section.names()[1],
        "url": reverse(f"{model_name}-list"),
        "detail_url_name": f"{model_name}-detail",
    }


class HomeView(LoginRequiredMixin, TemplateView):
    template_name = "main/home.html"

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            form=QueryForm(),
            sections=[
                section_context(section) | {"total": section.model.objects.count()}
                for section in SECTIONS
            ],
            **kwargs,
        )


class SearchView(LoginRequiredMixin, TemplateView):
    """Search every section at once, with the first results of each one."""

    template_name = "main/search.html"
    results_per_section = 5

    def get_context_data(self, **kwargs):
        form = QueryForm(self.request.GET)
        text = form.cleaned_data["q"] if form.is_valid() else ""
        results = []
        for section in SECTIONS if text else []:
            records = section.search(section.queryset.all(), text)
            total = records.count()
            if total:
                results.append(
                    section_context(section)
                    | {
                        "total": total,
                        "records": records.order_by(*section.default_order)[
                            : self.results_per_section
                        ],
                    }
                )
        return super().get_context_data(form=form, text=text, results=results, **kwargs)
