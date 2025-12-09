# Source / AI Citation
# Description: Django template tags for generating profile picture URLs using S3 and filtering user lists in templates.
# Source:
# AI Use: Generated with Gemini CLI on 2025-11-02.
#   Prompt: "Write Django template tags to get a user's profile picture URL from S3 using a utility function, and to filter a user out of a user list for template rendering."
# Notes:
from django import template
from marketplace.s3_utils import generate_presigned_url

register = template.Library()


@register.simple_tag
def get_profile_picture_url(user):
    if hasattr(user, "profile") and user.profile.profile_picture_key:
        return generate_presigned_url(user.profile.profile_picture_key)
    return ""


@register.filter
def user_list(users, user_to_exclude):
    return [user for user in users if user != user_to_exclude]
