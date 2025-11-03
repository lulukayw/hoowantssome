from django.urls import path, include
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("settings/", views.profile_settings_view, name="profile_settings"),
    path("profile/<uuid:pk>/", views.profile_detail_view, name="profile_detail"),
    path("ftue/dismiss/", views.dismiss_ftue_view, name="dismiss_ftue"),
    # moderator
    path("moderator/", views.moderator_dashboard, name="moderator_dashboard"),
    # listings
    path("listings/new/", views.listing_create_view, name="listing_create"),
    path("listings/<uuid:pk>/", views.listing_detail_view, name="listing_detail"),
    path("listings/<uuid:pk>/edit/", views.listing_update_view, name="listing_update"),
    path("listings/<uuid:pk>/hide/", views.listing_hide_view, name="listing_hide"),
    path(
        "listings/<uuid:pk>/unhide/", views.listing_unhide_view, name="listing_unhide"
    ),
    path(
        "listings/<uuid:pk>/delete/", views.listing_delete_view, name="listing_delete"
    ),
    # conversations
    path("conversations/", views.conversation_list_view, name="conversation_list"),
    path(
        "conversations/<uuid:conversation_id>/",
        views.conversation_list_view,
        name="conversation_list",
    ),
    path(
        "conversations/<uuid:conversation_id>/messages/",
        views.message_list_view,
        name="message_list",
    ),
    path(
        "listing/<uuid:listing_id>/message/",
        views.start_conversation_view,
        name="start_conversation",
    ),
]
