"""Small helpers for the templates."""

from django import template
from django.templatetags.static import static
from django.utils.html import format_html

register = template.Library()


@register.simple_tag
def icon(name):
    """Draws one small picture from static/pages/icons.svg, for example {% icon 'star' %}."""
    return format_html(
        '<svg class="icon" aria-hidden="true"><use href="{}#{}"/></svg>',
        static('pages/icons.svg'),
        name,
    )
