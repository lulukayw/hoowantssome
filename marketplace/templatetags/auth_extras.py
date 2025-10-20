from django import template
from django.contrib.auth.models import Group

register = template.Library()


@register.filter(name="is_in_group")
def has_group(user, group_name):
    """Usuage: {% if user|is_in_group:"GroupName" %} ... {% endif %}"""
    if user.is_authenticated:
        return user.groups.filter(name=group_name).exists()
    return False
