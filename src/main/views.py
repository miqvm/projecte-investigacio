from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F, Q
from django.urls import reverse_lazy
from django.views.generic import ListView, RedirectView


class IndexView(RedirectView):
    url = reverse_lazy("directsource-list")


class SearchListView(LoginRequiredMixin, ListView):
    """A read-only list with search, filters and order, all in the address."""

    paginate_by = 25
    form_class = None
    # Fields of the form and the lookup each one applies.
    filters = {}
    search_fields = []
    # Choices of the "sort" field, applied before the default order.
    orders = {
        "date": F("date").asc(nulls_last=True),
        "-date": F("date").desc(nulls_last=True),
    }
    default_order = ["title", "pk"]
    # What the list calls its records, if not like the model.
    verbose_name = None
    verbose_name_plural = None

    def get_queryset(self):
        self.form = self.form_class(self.request.GET)
        if not self.form.is_valid():
            return self.model.objects.none()
        data = self.form.cleaned_data

        queryset = super().get_queryset()
        for name, lookup in self.filters.items():
            if data[name] not in (None, ""):
                queryset = queryset.filter(**{lookup: data[name]})

        # Every word must appear, each in any field. One query per word: MySQL
        # takes many seconds to plan a single query that joins them all.
        found = None
        for word in set(data["q"].split()):
            matches = Q()
            for field in self.search_fields:
                matches |= Q(**{f"{field}__icontains": word})
            pks = set(self.model.objects.filter(matches).values_list("pk", flat=True))
            found = pks if found is None else found & pks
        if found is not None:
            queryset = queryset.filter(pk__in=found)

        order = [self.orders[data["sort"]]] if data["sort"] else []
        return queryset.order_by(*order, *self.default_order)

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
            verbose_name=self.verbose_name or self.model._meta.verbose_name,
            verbose_name_plural=(
                self.verbose_name_plural or self.model._meta.verbose_name_plural
            ),
            **kwargs,
        )
