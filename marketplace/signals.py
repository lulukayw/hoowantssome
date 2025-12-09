from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from .models import Profile, User
from allauth.account.signals import user_logged_in
from django.contrib import messages
from django.shortcuts import redirect
import random
import string


# Source / AI Citation
# Description: Django signal handlers for automatic user profile creation, unique nickname generation, and profile saving on user creation and update.
# Source:
# AI Use: Generated with Gemini CLI on 2025-11-16.
#   Prompt: "Write Django signal handlers to create a user profile and generate a unique nickname when a new user is created, and ensure the profile is saved on user updates. Use post_save signals and custom logic for nickname uniqueness."
# Notes: Modified to match custom user and profile models, and to use project-specific nickname generation logic.
def generate_unique_nickname(first_name, username):
    base_name = first_name.lower() if first_name else username.lower()
    # Generate a random 4-digit suffix
    suffix = "".join(random.choices(string.digits, k=4))
    nickname = f"{base_name}{suffix}"
    # Ensure the generated nickname is unique
    while User.objects.filter(profile__nickname=nickname).exists():
        suffix = "".join(random.choices(string.digits, k=4))
        nickname = f"{base_name}{suffix}"
    return nickname


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        full_name = f"{instance.first_name} {instance.last_name}".strip()
        nickname = generate_unique_nickname(instance.first_name, instance.username)
        Profile.objects.create(user=instance, display_name=full_name, nickname=nickname)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()


# Source / AI Citation
# Description: Django signal handler to prevent login for suspended users and display an error message using django-allauth.
# Source:
# AI Use: Generated with Gemini CLI on 2025-11-16.
#   Prompt: "Write a Django signal handler using django-allauth to log out suspended users upon login attempt and show an error message."
# Notes: Modified error message.
@receiver(user_logged_in)
def prevent_suspended_login(request, user, **kwargs):
    if user.is_suspended:
        from django.contrib.auth import logout

        logout(request)
        messages.error(request, "Your account is suspended. Contact an administrator.")
