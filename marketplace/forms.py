from django import forms
from .models import User, Profile, Listing, Category, Message


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name"]
        widgets = {
            "first_name": forms.TextInput(
                attrs={"class": "input input-bordered w-full"}
            ),
            "last_name": forms.TextInput(
                attrs={"class": "input input-bordered w-full"}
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
        fields = ["bio", "sustainability_interests", "profile_picture"]

        widgets = {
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
        widget=forms.SelectMultiple(attrs={"class": "select select-bordered w-full"}),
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
