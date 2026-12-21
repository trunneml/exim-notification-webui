from typing import Any

from django import forms
from django.contrib import admin, messages
from django.http import HttpRequest
from django.utils.crypto import get_random_string

from exim_notification_webui.models import NotifyAccount, NotifyClient
from exim_notification_webui.settings import (
    CLIENT_PASSWORD_ALPHABET,
    CLIENT_PASSWORD_LENGTH,
    CLIENT_USERNAME_ALPHABET,
    CLIENT_USERNAME_GROUP_LENGTH,
    CLIENT_USERNAME_GROUPS,
)


class NotifyClientAdminForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        help_text="Shown once after saving. Leave empty to keep the current password.",
    )

    class Meta:
        model = NotifyClient
        fields = ("account", "name", "username", "destination", "enabled")

    @staticmethod
    def generate_username() -> str:
        """Return a random username of groups that are easy to read and type."""
        return "-".join(
            get_random_string(CLIENT_USERNAME_GROUP_LENGTH, CLIENT_USERNAME_ALPHABET)
            for _ in range(CLIENT_USERNAME_GROUPS)
        )

    @staticmethod
    def generate_password() -> str:
        """Return a random client password of letters and digits."""
        return get_random_string(CLIENT_PASSWORD_LENGTH, CLIENT_PASSWORD_ALPHABET)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        # Not `pk is None`: the UUID primary key is set before the first save.
        if self.instance._state.adding:
            self.fields["username"].initial = self.generate_username()
            self.fields["password"].initial = self.generate_password()

    def clean(self) -> dict[str, Any] | None:
        cleaned_data = super().clean()
        # Before the model's full_clean(), which checks the password.
        self.instance.password = self.cleaned_data.get("password", "")
        return cleaned_data


@admin.register(NotifyAccount)
class NotifyAccountAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(NotifyClient)
class NotifyClientAdmin(admin.ModelAdmin):
    form = NotifyClientAdminForm
    list_display = ("name", "username", "account", "destination", "enabled")
    list_filter = ("account", "enabled")

    def save_model(
        self, request: HttpRequest, obj: NotifyClient, form: forms.Form, change: bool
    ) -> None:
        super().save_model(request, obj, form, change)
        if form.cleaned_data["password"]:
            messages.success(
                request,
                f"Login of {obj}: username {obj.username}, "
                f"password {form.cleaned_data['password']}. "
                "The password is not shown again.",
            )
