from django import template

register = template.Library()


@register.filter
def short_list(items, limit=3):
    """Join the first items and count the rest: "Anna, Joan, Marta i 2 més"."""
    items = [str(item) for item in items]
    text = ", ".join(items[:limit])
    if len(items) > limit:
        text += f" i {len(items) - limit} més"
    return text
