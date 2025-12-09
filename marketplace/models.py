# Source / AI Citation
# Description: Django models for user accounts, profiles, organizations, listings, conversations, messaging, flags, ratings, and notifications.
# Source:
# AI Use: Generated with Gemini CLI on 2025-11-02.
#   Prompt: "Write Django model classes for a marketplace app, including custom user model, profile, organization with membership and permissions, listing with categories and media, conversation and messaging, flagging system, user ratings, and notifications. Use UUIDs for primary keys, support organization-level permissions, listing whitelists, and profile nicknames."
# Notes: Removed status field of user model, edited help texts, and made other small changes to the data type of model columns.
import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.apps import apps
from django.core.validators import MinValueValidator


class User(AbstractUser):
    # class Status(models.TextChoices):
    #     ACTIVE = "ACTIVE", "Active"
    #     BANNED = "BANNED", "Banned"
    #     SUSPENDED = "SUSPENDED", "Suspended"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # status = models.CharField(
    #     max_length=10, choices=Status.choices, default=Status.ACTIVE
    # )
    has_dismissed_ftue = models.BooleanField(
        default=False,
        help_text="Indicates if the user has dismissed the First Time User Experience card.",
    )
    is_suspended = models.BooleanField(default=False)

    def __str__(self):
        return self.username


class Profile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    bio = models.TextField(blank=True)
    sustainability_interests = models.TextField(blank=True)
    profile_picture_key = models.CharField(max_length=1024, blank=True)
    nickname = models.CharField(max_length=30, unique=True, null=True, blank=True)
    use_nickname = models.BooleanField(default=False)
    display_name = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile for {self.display_name}"


class Organization(models.Model):
    class AccessCriteria(models.TextChoices):
        ANYONE = "ANYONE", "Anyone can join"
        EMAIL_LIST = "EMAIL_LIST", "By approved email list"

    class ListingPermission(models.TextChoices):
        ALL_MEMBERS = "ALL_MEMBERS", "All members can create listings"
        MODS_AND_OWNER = (
            "MODS_AND_OWNER",
            "Only moderators and owner can create listings",
        )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_organizations",
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="OrganizationMember",
        related_name="organizations",
    )
    access_criteria = models.CharField(
        max_length=20, choices=AccessCriteria.choices, default=AccessCriteria.ANYONE
    )
    listing_creation_permission = models.CharField(
        max_length=20,
        choices=ListingPermission.choices,
        default=ListingPermission.ALL_MEMBERS,
    )
    allowed_emails = models.TextField(
        blank=True,
        help_text="Comma-separated list of emails if access is restricted by email list.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class OrganizationMember(models.Model):
    class Role(models.TextChoices):
        OWNER = "OWNER", "Owner"
        MODERATOR = "MODERATOR", "Moderator"
        MEMBER = "MEMBER", "Member"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)
    can_create_listings = models.BooleanField(
        default=True,
        help_text="Overrides organization-level permissions for this specific user.",
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("organization", "user")

    def __str__(self):
        return f"{self.user.profile.display_name} in {self.organization.name} as {self.get_role_display()}"


class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"



# AI Use: Generated with ChatGPT 5.1 on 10/23/2025
# Prompt: Generate a listing model that has the following categories: Listing type, lending period, status, categories, collaborators.

class Listing(models.Model):
    class ListingType(models.TextChoices):
        SELL = "SELL", "Sell"
        LEND = "LEND", "Lend"
        SERVICE = "SERVICE", "Service"

    class LendingPeriod(models.TextChoices):
        PER_DAY = "PER_DAY", "Per Day"
        PER_WEEK = "PER_WEEK", "Per Week"
        PER_MONTH = "PER_MONTH", "Per Month"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        HIDDEN_BY_USER = "HIDDEN_BY_USER", "Hidden by User"
        HIDDEN_BY_MODERATOR = "HIDDEN_BY_MODERATOR", "Hidden by Moderator"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    description = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings"
    )
    collaborators = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="collaborated_listings"
    )
    organization = models.ForeignKey(
        Organization,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="listings",
    )
    listing_type = models.CharField(
        max_length=10, choices=ListingType.choices, default=ListingType.SELL
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )

    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="listings"
    )
    custom_category_name = models.CharField(
        max_length=50, blank=True, help_text="Used only if the category is 'Other'"
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        null=False,
        blank=False,
        default=0,
        help_text="Price for selling or the rate for lending/services.",
    )
    lending_period = models.CharField(
        max_length=10,
        choices=LendingPeriod.choices,
        null=True,
        blank=True,
        help_text="Required if listing type is 'Lend' and a price is set.",
    )

    unique_views = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="viewed_listings",
        editable=False,
    )

    whitelist_enabled = models.BooleanField(
        default=False,
        help_text="If enabled, only users in the whitelist can view this listing.",
    )
    allowed_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="whitelisted_listings",
        help_text="Users allowed to view this listing if whitelist is enabled.",
    )

    def is_visible_to(self, user):
        """Check if a user can view this listing."""
        if not self.whitelist_enabled:
            return True  # Public listing, everyone can see

        if user and user.is_authenticated:
            # Author and staff can always see
            if user.is_staff or user == self.author:
                return True
            # Check if user is whitelisted
            return self.allowed_users.filter(pk=user.pk).exists()

        return False  # Anonymous users can't see whitelisted listings

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class ListingMedia(models.Model):
    class MediaType(models.TextChoices):
        IMAGE = "IMAGE", "Image"
        VIDEO = "VIDEO", "Video"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="media")
    media_type = models.CharField(max_length=5, choices=MediaType.choices)
    s3_key = models.CharField(max_length=1024)
    upload_order = models.PositiveIntegerField(
        default=0, help_text="Order in which media is displayed."
    )

    class Meta:
        ordering = ["upload_order"]

    def __str__(self):
        return f"{self.get_media_type_display()} for {self.listing.title}"


# AI Citation
# Description: Messaging System Models
# Source: Gemini 2.5 Pro Model
#   (aistudio.google.com)
# AI Use: Generated with Gemini on 2025-10-24.
#   Prompt: "How do I implement messaging system models, including conversation list, message list, and starting conversations in model.py"
class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="conversations"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    last_message_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Conversation {self.id}"


class Message(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages"
    )
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["timestamp"]

    def __str__(self):
        return f"Message from {self.sender.profile.display_name} at {self.timestamp}"


class Flag(models.Model):
    class ContentType(models.TextChoices):
        LISTING = "LISTING", "Listing"
        USER = "USER", "User"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        RESOLVED = "RESOLVED", "Resolved"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reported_flags",
    )
    reason = models.TextField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.OPEN
    )
    created_at = models.DateTimeField(auto_now_add=True)

    content_type = models.CharField(max_length=10, choices=ContentType.choices)
    flagged_listing = models.ForeignKey(
        Listing, null=True, blank=True, on_delete=models.CASCADE, related_name="flags"
    )
    flagged_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="flags_received",
    )

    def __str__(self):
        return f"Flag {self.id} by {self.reporter.profile.display_name}"


class UserRating(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rated_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ratings_received",
    )
    rater = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ratings_given"
    )
    rating = models.PositiveSmallIntegerField(
        choices=[(i, i) for i in range(1, 6)]
    )  # 1 to 5 stars
    comment = models.TextField(blank=True)
    is_void = models.BooleanField(
        default=False,
        help_text="If True, this rating is not counted (e.g., rater was banned).",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("rated_user", "rater")

    def __str__(self):
        return f"Rating for {self.rated_user.profile.display_name} by {self.rater.profile.display_name}"


class Notification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    content = models.TextField()
    link = models.URLField(
        blank=True, help_text="A URL to the relevant page (e.g., a message or listing)."
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Notification for {self.recipient.profile.display_name}"
