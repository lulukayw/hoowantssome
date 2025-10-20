from django.shortcuts import render, redirect
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import HttpResponse


def is_moderator(user):
    return user.is_authenticated and user.groups.filter(name="Moderator").exists()


def home(request):
    return render(request, "marketplace/home.html", {"user": request.user})


@login_required
def settings_view(request):
    return render(request, "marketplace/settings.html", {"user": request.user})


@user_passes_test(is_moderator, login_url="home")
def moderator_dashboard(request):
    return render(request, "marketplace/moderator_dashboard.html")
