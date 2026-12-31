from django.urls import path

from items.views import (
    BibliographicResourceAutocomplete,
    CategoryAutocomplete,
    KeyWordAutocomplete,
    DirectSourceAutocomplete,
    DirectSourceDetailView,
    DirectSourceListView,
    LocationAutocomplete,
    MaterialAutocomplete,
)

urlpatterns = [
    path(
        "fonts-directes/",
        DirectSourceListView.as_view(),
        name="directsource-list",
    ),
    path(
        "fonts-directes/<int:pk>/",
        DirectSourceDetailView.as_view(),
        name="directsource-detail",
    ),
    path(
        "autocomplete/category",
        CategoryAutocomplete.as_view(),
        name="autocomplete-category",
    ),
    path(
        "autocomplete/keyword",
        KeyWordAutocomplete.as_view(),
        name="autocomplete-keyword",
    ),
    path(
        "autocomplete/directsource",
        DirectSourceAutocomplete.as_view(),
        name="autocomplete-directsource",
    ),
    path(
        "autocomplete/location",
        LocationAutocomplete.as_view(),
        name="autocomplete-location",
    ),
    path(
        "autocomplete/bibliographicresource",
        BibliographicResourceAutocomplete.as_view(),
        name="autocomplete-bibliographicresource",
    ),
    path(
        "autocomplete/material",
        MaterialAutocomplete.as_view(),
        name="autocomplete-material",
    ),
]
