from dal import autocomplete
from django import forms

from items.models import (
    BibliographicResource,
    Category,
    DirectSource,
    KeyWord,
    Location,
    Material,
)
from main.forms import SearchForm, YearsForm
from people.models import (
    BibliographicResourceAuthor,
    Collective,
    DirectSourceAuthor,
)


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


class DirectSourceFilterForm(YearsForm, SearchForm):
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
    critical = forms.TypedChoiceField(
        label="Component crític",
        choices=[("", "Tots"), ("yes", "Sí"), ("no", "No")],
        coerce=lambda value: value == "yes",
        empty_value=None,
        required=False,
    )

    field_order = [
        "category",
        "author",
        "collective",
        "location",
        "material",
        "nature",
        "critical",
        "year_from",
        "year_to",
    ]


class BibliographicResourceFilterForm(YearsForm, SearchForm):
    category = forms.ModelChoiceField(
        Category.objects.all(), label="Categoria", required=False, empty_label="Totes"
    )
    author = forms.ModelChoiceField(
        BibliographicResourceAuthor.objects.order_by("name", "surnames"),
        label="Autor",
        required=False,
        empty_label="Tots",
    )
    key_word = forms.ModelChoiceField(
        KeyWord.objects.all(), label="Paraula clau", required=False, empty_label="Totes"
    )

    field_order = ["category", "author", "key_word", "year_from", "year_to"]
