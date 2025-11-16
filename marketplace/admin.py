from django.contrib import admin
from .models import (
    User,
    Profile,
    Organization,
    OrganizationMember,
    Category,
    Listing,
    ListingMedia,
    Conversation,
    Message,
    Flag,
    UserRating,
    Notification,
)

admin.site.register(User)
admin.site.register(Profile)
admin.site.register(Organization)
admin.site.register(OrganizationMember)
admin.site.register(Category)
admin.site.register(Listing)
admin.site.register(ListingMedia)
admin.site.register(Conversation)
admin.site.register(Message)
admin.site.register(Flag)
admin.site.register(UserRating)
admin.site.register(Notification)
