from django.contrib.auth.backends import ModelBackend


class ActiveUserBackend(ModelBackend):
    """
    Custom backend that prevents suspended users from logging in.
    Works safely even before models are fully loaded.
    """

    def user_can_authenticate(self, user):
        # Call the parent first
        is_usable = super().user_can_authenticate(user)
        if not is_usable:
            return False

        # Block users who are suspended
        if getattr(user, "is_suspended", False):
            return False
        return True
