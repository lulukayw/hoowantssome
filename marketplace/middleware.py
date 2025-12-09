# AI Use: Generated with ChatGPT on 11/8/2025
# Prompt: Generate a file prevent dual messages of "you've been signed in" and "You cannot log in" 
# Notes: Utilized to fix dual conflicting message issue when suspended users sign in

from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect


class SuspendedUserMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and getattr(
            request.user, "is_suspended", False
        ):
            # Prevent suspended users from doing anything except logout
            if request.path not in ["/logout/", "/admin/logout/"]:
                # Clear any prior success messages (like "Successfully signed in")
                storage = messages.get_messages(request)
                list(storage)  # iterate to clear

                logout(request)
                messages.error(
                    request, "Your account is suspended. Contact an administrator."
                )
                return redirect("home")
        return self.get_response(request)
