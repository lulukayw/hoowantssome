import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings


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
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile for {self.user.username}"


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
        return f"{self.user.username} in {self.organization.name} as {self.get_role_display()}"


class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Categories"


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
        null=True,
        blank=True,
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
        return f"Message from {self.sender.username} at {self.timestamp}"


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
        related_name="flags",
    )

    def __str__(self):
        return f"Flag {self.id} by {self.reporter.username}"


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
        return f"Rating for {self.rated_user.username} by {self.rater.username}"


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
        return f"Notification for {self.recipient.username}"
