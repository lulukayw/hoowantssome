# marketplace/urls.py

from django.urls import path, include
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    # path("account/", views.account_view, name="account_view"),  # account page
    path("settings/", views.settings_view, name="settings_view"),
    path("moderator/", views.moderator_dashboard, name="moderator_dashboard"),
]
