from django import template

from apps.core.services import feature_enabled

register = template.Library()


@register.simple_tag
def feature_on(key):
    """{% feature_on "payroll" as payroll %}{% if payroll %}...{% endif %}"""
    return feature_enabled(key)
