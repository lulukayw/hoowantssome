from django import forms
from .models import User, Profile, Listing, Category, Message, Flag


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name"]
        widgets = {
            "first_name": forms.TextInput(
                attrs={"class": "input input-bordered w-full", "readonly": "readonly"}
            ),
            "last_name": forms.TextInput(
                attrs={"class": "input input-bordered w-full", "readonly": "readonly"}
            ),
        }


class ProfileUpdateForm(forms.ModelForm):
    profile_picture = forms.ImageField(
        required=False,
        widget=forms.ClearableFileInput(
            attrs={"class": "file-input file-input-bordered w-full"}
        ),
    )

    class Meta:
        model = Profile
        fields = [
            "nickname",
            "use_nickname",
            "bio",
            "sustainability_interests",
            "profile_picture",
        ]

        widgets = {
            "nickname": forms.TextInput(attrs={"class": "input input-bordered w-full"}),
            "use_nickname": forms.CheckboxInput(attrs={"class": "toggle"}),
            "bio": forms.Textarea(
                attrs={
                    "class": "textarea textarea-bordered h-24 w-full",
                    "placeholder": "Tell us a bit about yourself...",
                }
            ),
            "sustainability_interests": forms.Textarea(
                attrs={
                    "class": "textarea textarea-bordered h-24 w-full",
                    "placeholder": "Tell us about your sustainability interests...",
                }
            ),
        }

    def clean_nickname(self):
        nickname = self.cleaned_data["nickname"]
        if (
            Profile.objects.filter(nickname=nickname)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError("This nickname is already in use.")
        return nickname


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = single_file_clean(data, initial)
        return result


class ListingForm(forms.ModelForm):
    media_files = MultipleFileField(
        required=False,
        label="Photos & Videos",
        widget=MultipleFileInput(
            attrs={"multiple": True, "class": "file-input file-input-bordered w-full"}
        ),
    )
    collaborators = forms.ModelMultipleChoiceField(
        queryset=User.objects.all(),
        required=False,
        widget=forms.SelectMultiple(
            attrs={
                "class": "tomselect w-full",
                "data-placeholder": "Search and select users...",
                "id": "id_collaborators",
            }
        ),
        label="Collaborators",
        help_text="Users who collaborated on this listing.",
    )

    # if whitelist_enabled is checked, show the whitelist field
    whitelist_enabled = forms.BooleanField(
        required=False,
        label="Enable whitelist (private listing)",
        widget=forms.CheckboxInput(
            attrs={"id": "id_whitelist_enabled", "class": "toggle toggle-primary"}
        ),
    )

    # searchable multi-select for whitelist users
    allowed_users = forms.ModelMultipleChoiceField(
        queryset=User.objects.all(),
        required=False,
        widget=forms.SelectMultiple(
            attrs={
                "class": "tomselect w-full",
                "data-placeholder": "Search and select users...",
                "id": "id_allowed_users",
            }
        ),
        label="Whitelist users",
        help_text="Users allowed to view this listing when whitelist is enabled.",
    )

    class Meta:
        model = Listing
        fields = [
            "title",
            "description",
            "listing_type",
            "category",
            "custom_category_name",
            "price",
            "lending_period",
            "collaborators",
            "allowed_users",
            "whitelist_enabled",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "input input-bordered w-full",
                    "placeholder": "e.g., Vintage Leather Sofa",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "textarea textarea-bordered w-full h-32",
                    "placeholder": "Describe your item in detail...",
                }
            ),
            "listing_type": forms.Select(
                attrs={"class": "select select-bordered w-full"}
            ),
            "category": forms.Select(attrs={"class": "select select-bordered w-full"}),
            "custom_category_name": forms.TextInput(
                attrs={
                    "class": "input input-bordered w-full",
                    "placeholder": "e.g., Garden Supplies",
                }
            ),
            "price": forms.NumberInput(
                attrs={
                    "class": "input input-bordered w-full",
                    "placeholder": "Leave blank if free",
                }
            ),
            "lending_period": forms.Select(
                attrs={"class": "select select-bordered w-full"}
            ),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.all()
        self.fields["category"].empty_label = "Select a category"
        self.fields["lending_period"].empty_label = "Select a period"
        if user:
            self.fields["collaborators"].queryset = User.objects.exclude(pk=user.pk)
            self.fields["allowed_users"].queryset = User.objects.exclude(pk=user.pk)
        else:
            self.fields["allowed_users"].queryset = User.objects.exclude(pk=user.pk)

        if self.instance.pk and user:
            initial_users = self.instance.allowed_users.all()
            if user in initial_users:
                self.instance.allowed_users.remove(user)


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["content"]
        widgets = {
            "content": forms.Textarea(
                attrs={
                    "class": "textarea textarea-bordered w-full h-10 resize-none",
                    "placeholder": "Send a message...",
                }
            ),
        }


class FlagForm(forms.ModelForm):
    class Meta:
        model = Flag
        fields = ["reason"]
        widgets = {
            "reason": forms.Textarea(
                attrs={
                    "class": "textarea textarea-bordered w-full h-24",
                    "placeholder": "Please provide a reason for flagging this listing.",
                }
            ),
        }
