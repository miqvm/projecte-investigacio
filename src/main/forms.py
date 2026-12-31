from django import forms


class QueryForm(forms.Form):
    q = forms.CharField(
        label="Cerca",
        required=False,
        max_length=200,
        widget=forms.TextInput({"type": "search"}),
    )


class SearchForm(QueryForm):
    """Search and order of a list. Subclasses add its filters."""

    sort = forms.ChoiceField(
        label="Ordena per",
        choices=[
            ("", "Títol"),
            ("date", "Data, més antigues primer"),
            ("-date", "Data, més recents primer"),
        ],
        required=False,
    )

    def filter_fields(self):
        return [field for field in self if field.name not in ("q", "sort")]


class YearsForm(forms.Form):
    """Filter by a range of years."""

    year_from = forms.IntegerField(
        label="Des de l'any", required=False, min_value=1, max_value=9999
    )
    year_to = forms.IntegerField(
        label="Fins a l'any", required=False, min_value=1, max_value=9999
    )
