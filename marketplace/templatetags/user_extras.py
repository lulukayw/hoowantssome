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
