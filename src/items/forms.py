from dal import autocomplete
from django import forms

from items.models import (
    BibliographicResource,
    Category,
    DirectSource,
    Location,
    Material,
)
from people.models import Collective, DirectSourceAuthor


class DirectSourceAdminForm(forms.ModelForm):
    class Meta:
        model = DirectSource
        fields = "__all__"
        widgets = {
            "authors": autocomplete.ModelSelect2Multiple(
                url="autocomplete-directsourceauthor"
            ),
            "categories": autocomplete.ModelSelect2Multiple(
                url="autocomplete-category"
            ),
            "location": autocomplete.ModelSelect2(url="autocomplete-location"),
            "collective": autocomplete.ModelSelect2(url="autocomplete-collective"),
            "materials": autocomplete.ModelSelect2Multiple(url="autocomplete-material"),
        }


class BibliographicResourceAdminForm(forms.ModelForm):
    class Meta:
        model = BibliographicResource
        fields = "__all__"
        widgets = {
            "authors": autocomplete.ModelSelect2Multiple(
                url="autocomplete-bibliographicresourceauthor"
            ),
            "categories": autocomplete.ModelSelect2Multiple(
                url="autocomplete-category"
            ),
            "key_words": autocomplete.ModelSelect2Multiple(url="autocomplete-keyword"),
            "direct_sources": autocomplete.ModelSelect2Multiple(
                url="autocomplete-directsource"
            ),
        }


class BibliographicResourceInlineForm(forms.ModelForm):
    class Meta:
        model = BibliographicResource.direct_sources.through
        fields = "__all__"
        widgets = {
            "bibliographicresource": autocomplete.ModelSelect2(
                url="autocomplete-bibliographicresource"
            ),
        }


class DirectSourceFilterForm(forms.Form):
    """Search, filters and order of the list of sources, all in the address."""

    SORT_CHOICES = [
        ("", "Títol"),
        ("date", "Data, més antigues primer"),
        ("-date", "Data, més recents primer"),
    ]

    q = forms.CharField(
        label="Cerca",
        required=False,
        max_length=200,
        widget=forms.TextInput({"type": "search"}),
    )
    sort = forms.ChoiceField(label="Ordena per", choices=SORT_CHOICES, required=False)
    category = forms.ModelChoiceField(
        Category.objects.all(), label="Categoria", required=False, empty_label="Totes"
    )
    author = forms.ModelChoiceField(
        DirectSourceAuthor.objects.order_by("name", "surnames"),
        label="Autor",
        required=False,
        empty_label="Tots",
    )
    collective = forms.ModelChoiceField(
        Collective.objects.all(), label="Col·lectiu", required=False, empty_label="Tots"
    )
    location = forms.ModelChoiceField(
        Location.objects.all(), label="Ubicació", required=False, empty_label="Totes"
    )
    material = forms.ModelChoiceField(
        Material.objects.all(), label="Material", required=False, empty_label="Tots"
    )
    nature = forms.ChoiceField(
        label="Naturalesa de l'obra",
        choices=[("", "Totes"), *DirectSource.WORKS_NATURE_CHOICES],
        required=False,
    )
    critical = forms.ChoiceField(
        label="Component crític",
        choices=[("", "Tots"), ("yes", "Sí"), ("no", "No")],
        required=False,
    )
    year_from = forms.IntegerField(
        label="Des de l'any", required=False, min_value=1, max_value=9999
    )
    year_to = forms.IntegerField(
        label="Fins a l'any", required=False, min_value=1, max_value=9999
    )

    def filter_fields(self):
        return [field for field in self if field.name not in ("q", "sort")]
