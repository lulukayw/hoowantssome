# Source / AI Citation
# Description: Django template filter to check if a user belongs to a specific group for use in templates to check if user is in Moderator group.
# Source:
# AI Use: Generated with Gemini CLI on 2025-10-20.
#   Prompt: "Write a Django template filter to check if a user is in a given group, for use in template conditionals. Include usage example in docstring."
# Notes: Modified usuage comment.
from django import template
from django.contrib.auth.models import Group

register = template.Library()


@register.filter(name="is_in_group")
def has_group(user, group_name):
    """Usuage: {% if user|is_in_group:"GroupName" %} ... {% endif %}"""
    if user.is_authenticated:
        return user.groups.filter(name=group_name).exists()
    return False
