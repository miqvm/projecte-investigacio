from dal import autocomplete
from django import forms

from main.forms import SearchForm
from people.models import Collective, Contact, DirectSourceAuthor


class ContactAdminForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = "__all__"
        widgets = {
            "tags": autocomplete.ModelSelect2Multiple(url="autocomplete-contacttag"),
        }


class DirectSourceAuthorAdminForm(forms.ModelForm):
    class Meta:
        model = DirectSourceAuthor
        fields = "__all__"
        widgets = {
            "collectives": autocomplete.ModelSelect2Multiple(
                url="autocomplete-collective"
            ),
        }


class DirectSourceAuthorInlineForm(forms.ModelForm):
    class Meta:
        model = DirectSourceAuthor.collectives.through
        fields = "__all__"
        widgets = {
            "directsourceauthor": autocomplete.ModelSelect2(
                url="autocomplete-directsourceauthor"
            ),
        }


class DirectSourceAuthorFilterForm(SearchForm):
    sort = forms.ChoiceField(
        label="Ordena per",
        choices=[
            ("", "Nom"),
            ("surnames", "Cognoms"),
            ("-works", "Nombre d'obres"),
        ],
        required=False,
    )
    collective = forms.ModelChoiceField(
        Collective.objects.all(), label="Col·lectiu", required=False, empty_label="Tots"
    )


class BibliographicResourceAuthorFilterForm(SearchForm):
    sort = forms.ChoiceField(
        label="Ordena per",
        choices=[
            ("", "Nom"),
            ("surnames", "Cognoms"),
            ("-works", "Nombre de recursos"),
        ],
        required=False,
    )


class CollectiveFilterForm(SearchForm):
    sort = forms.ChoiceField(
        label="Ordena per",
        choices=[
            ("", "Nom"),
            ("start", "Data d'inici"),
            ("-works", "Nombre d'obres"),
        ],
        required=False,
    )
