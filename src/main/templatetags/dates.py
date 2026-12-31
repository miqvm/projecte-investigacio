from django import template
from django.utils.formats import date_format

register = template.Library()


@register.filter
def approximate_date(value):
    """Show a date only as precisely as it is known.

    When the exact date of a work is unknown, it is stored as the first day of
    the month, or as 1 January if only the year is known.
    """
    if not value:
        return ""
    if value.day == 1 and value.month == 1:
        return date_format(value, "Y")
    month = date_format(value, r"F \d\e Y")
    if value.day == 1:
        return month
    # Django's own Catalan format leaves out this preposition.
    preposition = "d'" if month[0] in "ao" else "de "
    return f"{value.day} {preposition}{month}"
