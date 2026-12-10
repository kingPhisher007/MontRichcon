from django import template

from apps.accounts.services import has_perm_code

register = template.Library()


@register.filter
def can(user, code):
    """{% if user|can:"orders.add" %}...{% endif %}"""
    return has_perm_code(user, code)
