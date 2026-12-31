from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F, Q
from django.views.generic import ListView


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

    @classmethod
    def search(cls, queryset, text):
        """Keep the records with every word of the text, each in any field."""
        # One query per word: MySQL takes many seconds to plan a single query
        # that joins them all.
        found = None
        for word in set(text.split()):
            matches = Q()
            for field in cls.search_fields:
                matches |= Q(**{f"{field}__icontains": word})
            pks = set(cls.model.objects.filter(matches).values_list("pk", flat=True))
            found = pks if found is None else found & pks
        return queryset if found is None else queryset.filter(pk__in=found)

    @classmethod
    def names(cls):
        """Return what one record and several are called."""
        meta = cls.model._meta
        return (
            cls.verbose_name or meta.verbose_name,
            cls.verbose_name_plural or meta.verbose_name_plural,
        )

    def get_queryset(self):
        self.form = self.form_class(self.request.GET)
        if not self.form.is_valid():
            return self.model.objects.none()
        data = self.form.cleaned_data

        queryset = super().get_queryset()
        for name, lookup in self.filters.items():
            if data[name] not in (None, ""):
                queryset = queryset.filter(**{lookup: data[name]})

        queryset = self.search(queryset, data["q"])

        order = [self.orders[data["sort"]]] if data["sort"] else []
        return queryset.order_by(*order, *self.default_order)

    def get_context_data(self, **kwargs):
        query = self.request.GET.copy()
        query.pop("page", None)
        verbose_name, verbose_name_plural = self.names()
        return super().get_context_data(
            form=self.form,
            active_filters=sum(
                field.name in self.form.changed_data
                for field in self.form.filter_fields()
            ),
            filter_query=query.urlencode(),
            verbose_name=verbose_name,
            verbose_name_plural=verbose_name_plural,
            **kwargs,
        )
