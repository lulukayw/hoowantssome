from django.urls import path, include
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("settings/", views.profile_settings_view, name="profile_settings"),
    path("profile/<uuid:pk>/", views.profile_detail_view, name="profile_detail"),
    # moderator
    path("moderator/", views.moderator_dashboard, name="moderator_dashboard"),
    path(
        "moderator/flags/listing/<uuid:pk>/dismiss/",
        views.dismiss_listing_flag_view,
        name="dismiss_listing_flag",
    ),
    path(
        "moderator/listings/<uuid:pk>/hide/",
        views.moderator_hide_listing_view,
        name="moderator_hide_listing",
    ),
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
    path("listings/<uuid:pk>/flag/", views.flag_listing_view, name="flag_listing"),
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
        "conversations/unread_notifications/",
        views.unread_notifications_view,
        name="unread_notifications",
    ),
    path(
        "listing/<uuid:listing_id>/message/",
        views.start_conversation_view,
        name="start_conversation",
    ),
    # ftue
    path("onboarding/", views.onboarding_view, name="onboarding"),
    path("account/delete/", views.delete_account_view, name="delete_account"),
    path(
        "moderator/user/<uuid:pk>/suspend/",
        views.suspend_user_view,
        name="suspend_user",
    ),
    path(
        "moderator/user/<uuid:pk>/reinstate/",
        views.reinstate_user_view,
        name="reinstate_user",
    ),
    path("report_user/<uuid:pk>/", views.report_user_view, name="report_user"),
]
