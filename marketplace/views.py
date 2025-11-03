from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db.models import Q
from decimal import Decimal, InvalidOperation
from .models import User, Listing, ListingMedia, Category, Conversation, Message
from .forms import UserUpdateForm, ProfileUpdateForm, ListingForm, MessageForm
from .s3_utils import upload_file_to_s3, generate_presigned_url, delete_file_from_s3
import django.db.models as models
from django.http import JsonResponse


def is_moderator(user):
    return user.is_authenticated and user.groups.filter(name="Moderator").exists()


def home(request):
    if request.user.is_authenticated:
        listings = (
            Listing.objects.filter(
                models.Q(status=Listing.Status.ACTIVE)
                | models.Q(status=Listing.Status.HIDDEN_BY_USER, author=request.user)
            )
            .select_related("author", "category")
            .prefetch_related("media")
        )
    else:
        listings = (
            Listing.objects.filter(status=Listing.Status.ACTIVE)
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
        if min_price:
            listings = listings.filter(price__gte=Decimal(min_price))
        if max_price:
            listings = listings.filter(price__lte=Decimal(max_price))
    except InvalidOperation:
        pass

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
def moderator_dashboard(request):
    return render(request, "marketplace/moderator_dashboard.html")


@login_required
@require_POST
def dismiss_ftue_view(request):
    user = request.user
    if not user.has_dismissed_ftue:
        user.has_dismissed_ftue = True
        user.save()
    return redirect("home")


@login_required
def profile_settings_view(request):
    user = request.user
    profile = user.profile

    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=user)
        profile_form = ProfileUpdateForm(request.POST, request.FILES, instance=profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()

            uploaded_file = request.FILES.get("profile_picture")
            if uploaded_file:
                if profile.profile_picture_key:
                    delete_file_from_s3(profile.profile_picture_key)

                new_key = upload_file_to_s3(uploaded_file, "profile_pics")
                if new_key:
                    profile.profile_picture_key = new_key
                    profile.save()
                else:
                    messages.error(
                        request, "There was an error uploading your profile picture."
                    )

            messages.success(request, "Your profile has been updated successfully!")
            return redirect("profile_settings")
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

    if profile_user.profile.profile_picture_key:
        profile_picture_url = generate_presigned_url(
            profile_user.profile.profile_picture_key
        )

    context = {"profile_user": profile_user, "profile_picture_url": profile_picture_url}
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

    context = {
        "listing": listing,
        "media_urls": media_urls,
        "author_profile_picture_url": author_profile_picture_url,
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
    messages = conversation.messages.all()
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
                "sender": message.sender.username,
                "content": message.content,
                "timestamp": message.timestamp.isoformat(),
                "profile_picture_url": profile_picture_url,
            }
        )
    return JsonResponse({"messages": messages_data})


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
