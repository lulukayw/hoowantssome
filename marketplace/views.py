from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db.models import Q, Avg
from django.db.models import Case, When, IntegerField
from decimal import Decimal, InvalidOperation
from .models import (
    User,
    Listing,
    ListingMedia,
    Category,
    Conversation,
    UserRating,
    Profile,
    Flag,
)
from .forms import UserUpdateForm, ProfileUpdateForm, ListingForm, MessageForm, FlagForm
from .s3_utils import upload_file_to_s3, generate_presigned_url, delete_file_from_s3
import django.db.models as models
from django.http import Http404, JsonResponse
from django.contrib.auth import logout
from django.utils import timezone
from decimal import Decimal, InvalidOperation
from django.contrib import messages


def is_moderator(user):
    return user.is_authenticated and user.groups.filter(name="Moderator").exists()


# Source / AI Citation
# Description: Django view for marketplace home page, including listing filtering, sorting, and thumbnail generation.
# Source:
# AI Use: Generated with Gemini CLI on 2025-11-02.
#   Prompt: "Write a Django view to display marketplace listings with filters for category, type, price, and search query. Include sorting options."
# Notes: The listing filtering logic has been modified a few times since initial AI generated version.
def home(request):
    if request.user.is_authenticated:
        q = models.Q(status=Listing.Status.ACTIVE)
        q |= models.Q(status=Listing.Status.HIDDEN_BY_USER, author=request.user)
        q |= models.Q(allowed_users__in=[request.user])
        q |= models.Q(collaborators__in=[request.user])

        if is_moderator(request.user):
            q |= models.Q(status=Listing.Status.HIDDEN_BY_MODERATOR)

        listings = (
            Listing.objects.filter(q)
            .select_related("author", "category")
            .prefetch_related("media")
            .distinct()
        )
    else:
        listings = (
            Listing.objects.filter(
                status=Listing.Status.ACTIVE, whitelist_enabled=False
            )
            .select_related("author", "category")
            .prefetch_related("media")
        )

    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "")
    listing_type = request.GET.get("listing_type", "")
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    sort = request.GET.get("sort", "")

    if query:
        listings = listings.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )

    if category_id:
        listings = listings.filter(category__id=category_id)

    if listing_type:
        listings = listings.filter(listing_type=listing_type)

    try:
        min_price_val = Decimal(min_price) if min_price != "" else None
        max_price_val = Decimal(max_price) if max_price != "" else None
    except (InvalidOperation, ValueError):
        min_price_val = max_price_val = None
        messages.warning("Please enter a valid numeric value for prices.")

    # ensure min is less than max
    if (
        min_price_val is not None
        and max_price_val is not None
        and min_price_val > max_price_val
    ):
        messages.warning(request, "Minimum price cannot be greater than maximum price.")
        # Skip filtering
        min_price_val = None
        max_price_val = None
    else:
        if min_price_val is not None:
            listings = listings.filter(price__gte=min_price_val)
        if max_price_val is not None:
            listings = listings.filter(price__lte=max_price_val)

    if sort == "price_asc":
        listings = listings.order_by("price")
    elif sort == "price_desc":
        listings = listings.order_by("-price")
    elif sort == "title_asc":
        listings = listings.order_by("title")
    elif sort == "title_desc":
        listings = listings.order_by("-title")
    elif sort == "oldest":
        listings = listings.order_by("created_at")
    else:
        listings = listings.order_by("-created_at")

    categories = Category.objects.all().order_by("name")

    listings_with_media = []
    for listing in listings:
        first_media = listing.media.first()
        thumbnail_url = (
            generate_presigned_url(first_media.s3_key)
            if first_media and first_media.s3_key
            else None
        )
        listings_with_media.append(
            {
                "listing": listing,
                "thumbnail_url": thumbnail_url,
            }
        )

    return render(
        request,
        "marketplace/home.html",
        {
            "user": request.user,
            "listings_with_media": listings_with_media,
            "categories": categories,
            "query": query,
            "selected_category": category_id,
            "selected_listing_type": listing_type,
            "min_price": min_price,
            "max_price": max_price,
            "sort": sort,
        },
    )


@user_passes_test(is_moderator, login_url="home")
def suspend_user_view(request, pk):
    user = get_object_or_404(User, pk=pk)

    # don't let mods suspend other mods
    if user.groups.filter(name="Moderator").exists():
        messages.error(request, "You cannot suspend another moderator.")
        return redirect("moderator_dashboard")

    user.is_suspended = True
    user.save()
    messages.warning(request, f"{user.profile.display_name} has been suspended.")
    return redirect("moderator_dashboard")


@user_passes_test(is_moderator, login_url="home")
def reinstate_user_view(request, pk):
    user = get_object_or_404(User, pk=pk)
    user.is_suspended = False
    user.save()
    messages.success(request, f"{user.profile.display_name} has been reinstated.")
    return redirect("moderator_dashboard")


@user_passes_test(is_moderator, login_url="home")
def moderator_dashboard(request):
    # Summary stats
    total_listings = Listing.objects.filter(status=Listing.Status.ACTIVE).count()
    reported_listings_count = Flag.objects.filter(
        content_type=Flag.ContentType.LISTING,
        status=Flag.Status.OPEN,
    ).count()
    reported_users_count = Flag.objects.filter(
        content_type=Flag.ContentType.USER,
        status=Flag.Status.OPEN,
    ).count()

    today = timezone.now().date()
    new_users_today = User.objects.filter(date_joined__date=today).count()

    # All user data
    users = User.objects.select_related("profile").all().order_by("username")
    user_data = []
    for u in users:
        report_count = Flag.objects.filter(flagged_user=u).count()
        user_data.append(
            {
                "user": u,
                "email": u.email,
                "is_suspended": u.is_suspended,
                "is_moderator": u.groups.filter(name="Moderator").exists(),
                "report_count": report_count,
            }
        )

    # Include detailed reports
    user_reports = (
        Flag.objects.filter(content_type=Flag.ContentType.USER)
        .select_related("reporter__profile", "flagged_user__profile")
        .annotate(
            status_order=Case(
                When(status=Flag.Status.OPEN, then=0),
                When(status=Flag.Status.RESOLVED, then=1),
                default=2,
                output_field=IntegerField(),
            )
        )
        .order_by("status_order", "-created_at")
    )

    listing_reports = (
        Flag.objects.filter(content_type=Flag.ContentType.LISTING)
        .select_related("reporter__profile", "flagged_listing")
        .annotate(
            status_order=Case(
                When(status=Flag.Status.OPEN, then=0),
                When(status=Flag.Status.RESOLVED, then=1),
                default=2,
                output_field=IntegerField(),
            )
        )
        .order_by("status_order", "-created_at")
    )

    context = {
        "total_listings": total_listings,
        "reported_listings": reported_listings_count,
        "reported_users": reported_users_count,
        "new_users_today": new_users_today,
        "user_data": user_data,
        "user_reports": user_reports,
        "listing_reports": listing_reports,
    }
    return render(request, "marketplace/moderator_dashboard.html", context)


# AI Use: Generated with ChatGPT 5.1 on 10/19/2025
# Prompt: Generate a class in views.py that can allow users to report others
# Notes: Mainly utilized for for edge cases like users reporting themselves or duplicate reports

@login_required
@require_POST
def report_user_view(request, pk):
    """Allow a logged-in user to report another user."""
    reported_user = get_object_or_404(User, pk=pk)

    # Don’t allow users to report themselves
    if request.user == reported_user:
        messages.error(request, "You cannot report yourself.")
        return redirect("profile_detail", pk=pk)

    # Prevent duplicate open reports from the same reporter
    existing_flag = Flag.objects.filter(
        reporter=request.user,
        flagged_user=reported_user,
        status=Flag.Status.OPEN,
    ).first()
    if existing_flag:
        messages.warning(request, "You have already reported this user.")
        return redirect("profile_detail", pk=pk)

    # Create the new report
    reason = request.POST.get("reason", "No reason provided")
    Flag.objects.create(
        reporter=request.user,
        flagged_user=reported_user,
        reason=reason,
        content_type=Flag.ContentType.USER,
    )

    messages.success(request, "User has been reported for moderator review.")
    return redirect("profile_detail", pk=pk)


@login_required
def onboarding_view(request):
    user = request.user
    if user.has_dismissed_ftue:
        return redirect("home")

    if request.method == "POST":
        interests = request.POST.getlist("interests")
        norms_accepted = request.POST.get("norms_accepted") == "on"

        if not norms_accepted:
            messages.error(
                request, "You must agree to the community norms to continue."
            )
            return redirect(request.META.get("HTTP_REFERER", "home"))

        profile, created = Profile.objects.get_or_create(user=user)

        if interests:
            profile.sustainability_interests = ", ".join(interests)
            profile.save()

        user.has_dismissed_ftue = True
        user.save()

        messages.success(
            request,
            "Welcome aboard! Let's take a quick tour of the site.",
            extra_tags="start-tour",
        )

        return redirect("home")

    return redirect("home")


# Source / AI Citation
# Description: Django views for profile settings update and profile detail display, including profile picture upload via S3 and user ratings.
# Source:
# AI Use: Generated with Gemini CLI on 2025-11-02.
#   Prompt: "Write Django views for updating user profile settings, uploading profile pictures to S3."
# Notes: Modified to support nickname display, error handling, and S3 integration. Displaying ratings was added later.
@login_required
def profile_settings_view(request):
    user = request.user
    profile = user.profile

    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile = profile_form.save(commit=False)

            if profile.use_nickname:
                profile.display_name = profile.nickname
            else:
                profile.display_name = f"{user.first_name} {user.last_name}".strip()

            uploaded_file = request.FILES.get("profile_picture")
            if uploaded_file:
                if profile.profile_picture_key:
                    delete_file_from_s3(profile.profile_picture_key)

                new_key = upload_file_to_s3(uploaded_file, "profile_pics")
                if new_key:
                    profile.profile_picture_key = new_key
                else:
                    messages.error(
                        request, "There was an error uploading your profile picture."
                    )
            profile.save()
            messages.success(request, "Your profile has been updated successfully!")
            return redirect("profile_detail", pk=user.pk)
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        user_form = UserUpdateForm(instance=user)
        profile_form = ProfileUpdateForm(instance=profile)

    context = {
        "user_form": user_form,
        "profile_form": profile_form,
    }
    return render(request, "marketplace/settings.html", context)


def profile_detail_view(request, pk):
    profile_user = get_object_or_404(User, pk=pk)
    profile_picture_url = None

    if (
        request.method == "POST"
        and request.user.is_authenticated
        and request.user != profile_user
    ):
        rating_value = request.POST.get("rating")
        comment_text = request.POST.get("comment")

        # AI Citation
        # Description: Rating Submission Logic
        # Source: Gemini 2.5 Pro Model
        #   (aistudio.google.com)
        # AI Use: Generated with Gemini on 2025-11-14.
        #   Prompt: "How should I handle user rating submission in views.py"
        if rating_value:
            UserRating.objects.update_or_create(
                rated_user=profile_user,
                rater=request.user,
                defaults={"rating": rating_value, "comment": comment_text},
            )
            messages.success(
                request, f"Your review for {profile_user.username} has been submitted."
            )
            return redirect("profile_detail", pk=profile_user.pk)

    profile_picture_url = None
    if profile_user.profile.profile_picture_key:
        profile_picture_url = generate_presigned_url(
            profile_user.profile.profile_picture_key
        )

    ratings_received = UserRating.objects.filter(
        rated_user=profile_user, is_void=False
    ).order_by("-created_at")

    average_rating = ratings_received.aggregate(avg_rating=Avg("rating"))["avg_rating"]

    context = {
        "profile_user": profile_user,
        "profile_picture_url": profile_picture_url,
        "ratings": ratings_received,
        "average_rating": average_rating,
    }
    return render(request, "marketplace/profile_detail.html", context)


@login_required
def listing_create_view(request):
    if request.method == "POST":
        form = ListingForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.author = request.user
            listing.save()
            form.save_m2m()

            files = request.FILES.getlist("media_files")
            for index, file in enumerate(files):
                media_type = (
                    "IMAGE" if file.content_type.startswith("image") else "VIDEO"
                )
                key = upload_file_to_s3(file, "listing_media")
                if key:
                    ListingMedia.objects.create(
                        listing=listing,
                        media_type=media_type,
                        s3_key=key,
                        upload_order=index,
                    )

            messages.success(request, "Your listing has been created!")
            return redirect("listing_detail", pk=listing.pk)
    else:
        form = ListingForm(user=request.user)

    return render(
        request,
        "marketplace/listing_form.html",
        {"form": form, "form_title": "Create a New Listing"},
    )


def listing_detail_view(request, pk):
    listing = get_object_or_404(Listing, pk=pk)

    if not listing.is_visible_to(request.user):
        raise Http404("Listing not found")

    if listing.status == Listing.Status.HIDDEN_BY_USER:
        if not request.user.is_authenticated or request.user != listing.author:
            messages.error(request, "This listing is not available.")
            return redirect("home")
    elif listing.status == Listing.Status.HIDDEN_BY_MODERATOR:
        if not request.user.is_authenticated or not is_moderator(request.user):
            messages.error(request, "This listing is not available.")
            return redirect("home")

    media_urls = [
        generate_presigned_url(media.s3_key)
        for media in listing.media.all()
        if media.s3_key
    ]

    author_profile_picture_url = None
    if listing.author.profile.profile_picture_key:
        author_profile_picture_url = generate_presigned_url(
            listing.author.profile.profile_picture_key
        )
        # AI Citation
        # Description: Flagged Already Button Logic
        # Source: Gemini 2.5 Pro Model
        #   (aistudio.google.com)
        # AI Use: Generated with Gemini on 2025-12-01.
        #   Prompt: "How do I check if a user has already flagged a listing in Django views.py"

    user_has_flagged = False
    if request.user.is_authenticated:
        user_has_flagged = Flag.objects.filter(
            reporter=request.user, flagged_listing=listing, status=Flag.Status.OPEN
        ).exists()

    flag_form = FlagForm()

    # Prepare collaborators info with presigned profile picture URLs
    collaborators_info = []
    for collaborator in listing.collaborators.all():
        profile = getattr(collaborator, "profile", None)
        if profile and profile.profile_picture_key:
            profile_picture_url = generate_presigned_url(profile.profile_picture_key)
        else:
            profile_picture_url = None
        collaborators_info.append(
            {
                "pk": collaborator.pk,
                "display_name": profile.display_name
                if profile
                else collaborator.username,
                "profile_picture_url": profile_picture_url,
            }
        )

    context = {
        "listing": listing,
        "media_urls": media_urls,
        "author_profile_picture_url": author_profile_picture_url,
        "flag_form": flag_form,
        "user_has_flagged": user_has_flagged,
        "collaborators_info": collaborators_info,
    }
    return render(request, "marketplace/listing_detail.html", context)


@login_required
def listing_update_view(request, pk):
    listing = get_object_or_404(Listing, pk=pk, author=request.user)

    if request.method == "POST":
        form = ListingForm(
            request.POST, request.FILES, instance=listing, user=request.user
        )
        if form.is_valid():
            ids_to_delete = request.POST.getlist("delete_media")
            if ids_to_delete:
                media_to_delete = ListingMedia.objects.filter(
                    id__in=ids_to_delete, listing=listing
                )
                for media in media_to_delete:
                    delete_file_from_s3(media.s3_key)
                    media.delete()

            listing = form.save()

            files = request.FILES.getlist("media_files")
            if files:
                max_order = (
                    listing.media.aggregate(models.Max("upload_order"))[
                        "upload_order__max"
                    ]
                    or 0
                )
                for index, file in enumerate(files):
                    media_type = (
                        "IMAGE" if file.content_type.startswith("image") else "VIDEO"
                    )
                    key = upload_file_to_s3(file, "listing_media")
                    if key:
                        ListingMedia.objects.create(
                            listing=listing,
                            media_type=media_type,
                            s3_key=key,
                            upload_order=max_order + 1 + index,
                        )

            messages.success(request, "Your listing has been updated.")
            return redirect("listing_detail", pk=listing.pk)
    else:
        form = ListingForm(instance=listing, user=request.user)

    existing_media = []
    for media in listing.media.all():
        existing_media.append(
            {"id": media.id, "url": generate_presigned_url(media.s3_key)}
        )

    return render(
        request,
        "marketplace/listing_form.html",
        {
            "form": form,
            "listing": listing,
            "form_title": "Edit Your Listing",
            "existing_media": existing_media,
        },
    )


@login_required
@require_POST
def listing_hide_view(request, pk):
    listing = get_object_or_404(Listing, pk=pk, author=request.user)
    listing.status = Listing.Status.HIDDEN_BY_USER
    listing.save()
    messages.info(request, "Your listing has been hidden.")
    return redirect("home")


@login_required
@require_POST
def listing_unhide_view(request, pk):
    listing = get_object_or_404(Listing, pk=pk, author=request.user)
    listing.status = Listing.Status.ACTIVE
    listing.save()
    messages.success(request, "Your listing is now visible to everyone.")
    return redirect("home")


@login_required
@require_POST
def listing_delete_view(request, pk):
    listing = get_object_or_404(Listing, pk=pk, author=request.user)

    for media in listing.media.all():
        if media.s3_key:
            delete_file_from_s3(media.s3_key)

    listing_title = listing.title
    listing.delete()

    messages.success(
        request, f'Listing "{listing_title}" has been permanently deleted.'
    )
    return redirect("home")


@login_required
def conversation_list_view(request, conversation_id=None):
    conversations = request.user.conversations.all().order_by("-last_message_at")
    for conv in conversations:
        conv.has_unread_messages = (
            conv.messages.filter(is_read=False).exclude(sender=request.user).exists()
        )

    conversation = None
    form = None
    if conversation_id:
        conversation = get_object_or_404(
            Conversation, id=conversation_id, participants=request.user
        )
        if request.method == "POST":
            form = MessageForm(request.POST)
            if form.is_valid():
                message = form.save(commit=False)
                message.conversation = conversation
                message.sender = request.user
                message.save()
                return JsonResponse({"status": "ok"})
            else:
                return JsonResponse({"status": "error", "errors": form.errors})
        else:
            form = MessageForm()

    return render(
        request,
        "marketplace/conversation_list.html",
        {"conversations": conversations, "conversation": conversation, "form": form},
    )


@login_required
def message_list_view(request, conversation_id):
    conversation = get_object_or_404(
        Conversation, id=conversation_id, participants=request.user
    )
    messages = conversation.messages.select_related("sender__profile").all()
    # Mark messages as read
    messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    messages_data = []
    for message in messages:
        profile_picture_url = None
        if message.sender.profile.profile_picture_key:
            profile_picture_url = generate_presigned_url(
                message.sender.profile.profile_picture_key
            )

        messages_data.append(
            {
                "sender_id": str(message.sender.id),
                "sender_display_name": message.sender.profile.display_name,
                "content": message.content,
                "timestamp": message.timestamp.isoformat(),
                "profile_picture_url": profile_picture_url,
            }
        )
    return JsonResponse({"messages": messages_data})


@login_required
def unread_notifications_view(request):
    """Return unread messages (not sent by the current user) grouped by conversation.
    Minimal JSON used by client-side polling to show toast notifications.
    """
    unread = []
    conversations = request.user.conversations.all()
    for conv in conversations:
        msgs = conv.messages.filter(is_read=False).exclude(sender=request.user)
        if msgs.exists():
            last = msgs.order_by("-timestamp").select_related("sender__profile").first()
            unread.append(
                {
                    "conversation_id": str(conv.id),
                    "sender": last.sender.profile.display_name,
                    "content": last.content,
                    "timestamp": last.timestamp.isoformat(),
                }
            )

    return JsonResponse({"unread": unread})


@login_required
def start_conversation_view(request, listing_id):
    listing = get_object_or_404(Listing, id=listing_id)
    participants = list(
        set([request.user, listing.author] + list(listing.collaborators.all()))
    )

    # Check if a conversation with these participants already exists
    conversations = Conversation.objects.annotate(
        num_participants=models.Count("participants")
    ).filter(num_participants=len(participants))
    for participant in participants:
        conversations = conversations.filter(participants=participant)

    if conversations.exists():
        conversation = conversations.first()
    else:
        conversation = Conversation.objects.create()
        conversation.participants.add(*participants)

    return redirect("conversation_list", conversation_id=conversation.id)


@login_required
def delete_account_view(request):
    if request.method == "POST":
        user = request.user

        # Delete all conversations the user is a part of
        conversations = Conversation.objects.filter(participants=user)
        for conversation in conversations:
            conversation.delete()

        # Delete S3 profile picture (if any)
        if hasattr(user, "profile") and user.profile.profile_picture_key:
            delete_file_from_s3(user.profile.profile_picture_key)

        # Delete the user (cascades to related objects)
        user.delete()

        # Log them out
        logout(request)

        messages.success(
            request, "Your account and all associated data have been deleted."
        )
        return redirect("home")

    return render(request, "marketplace/confirm_delete_account.html")


# Source / AI Citation
# Description: Django views for flagging marketplace listings and handling flag status updates by moderators.
# Source:
# AI Use: Generated with Gemini CLI on 2025-11-16.
#   Prompt: "Write Django views to allow users to flag listings for moderator review and for moderators to resolve flags and hide listings."
# Notes: Modified to align with appropriate models.
@login_required
@require_POST
def flag_listing_view(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    form = FlagForm(request.POST)

    if form.is_valid():
        existing_flag = Flag.objects.filter(
            reporter=request.user,
            flagged_listing=listing,
            status=Flag.Status.OPEN,
        ).first()

        if existing_flag:
            messages.warning(request, "You have already flagged this listing.")
            return redirect("listing_detail", pk=pk)

        flag = form.save(commit=False)
        flag.reporter = request.user
        flag.flagged_listing = listing
        flag.content_type = Flag.ContentType.LISTING
        flag.save()

        messages.success(request, "The listing has been flagged for review.")

    else:
        messages.error(
            request, "There was an error flagging the listing. Please try again."
        )

    return redirect("listing_detail", pk=listing.pk)


@user_passes_test(is_moderator, login_url="home")
@require_POST
def dismiss_listing_flag_view(request, pk):
    flag = get_object_or_404(Flag, pk=pk, content_type=Flag.ContentType.LISTING)
    flag.status = Flag.Status.RESOLVED
    flag.save()

    messages.success(request, "The flag has been dismissed.")

    return redirect("moderator_dashboard")


@user_passes_test(is_moderator, login_url="home")
@require_POST
def moderator_hide_listing_view(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    listing.status = Listing.Status.HIDDEN_BY_MODERATOR
    listing.save()

    Flag.objects.filter(flagged_listing=listing, status=Flag.Status.OPEN).update(
        status=Flag.Status.RESOLVED
    )

    messages.warning(request, f'The listing "{listing.title}" has been hidden.')

    return redirect("moderator_dashboard")
