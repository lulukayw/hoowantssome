# AI Use: Generated with ChatGPT on 11/9/2025
# Prompt: Generate a file that can block suspended users 
# Notes: Mainly used for getattr function

from django.contrib.auth.backends import ModelBackend


class ActiveUserBackend(ModelBackend):

    def user_can_authenticate(self, user):
        # Call the parent first
        is_usable = super().user_can_authenticate(user)
        if not is_usable:
            return False

        # Block users who are suspended
        if getattr(user, "is_suspended", False):
            return False
        return True
