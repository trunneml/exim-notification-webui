import uuid
from typing import Any

import bcrypt
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from exim_notification_webui.settings import CLIENT_PASSWORD_BCRYPT_COST

# The relay compares logins in lower case.
validate_username = RegexValidator(
    r"^[a-z0-9._@-]+$",
    "Only lower-case letters, digits and . _ @ - are allowed.",
)

# The crypt strings that exim's crypteq reads: bcrypt, SHA-256 and SHA-512. DES is
# left out: a raw password of 13 letters looks the same and would be stored.
validate_password_hash = RegexValidator(
    r"^(\$2[aby]\$(0[4-9]|[12][0-9]|3[01])\$[./A-Za-z0-9]{53}"
    r"|\$5\$(rounds=[1-9][0-9]{3,8}\$)?[./A-Za-z0-9]{1,16}\$[./A-Za-z0-9]{43}"
    r"|\$6\$(rounds=[1-9][0-9]{3,8}\$)?[./A-Za-z0-9]{1,16}\$[./A-Za-z0-9]{86})\Z",
    "Only bcrypt, SHA-256 and SHA-512 crypt strings are allowed.",
)


class NotifyAccount(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)

    def __str__(self) -> str:
        return self.name


class NotifyClient(models.Model):
    # bcrypt reads only the first 72 bytes; the bcrypt package refuses longer input.
    BCRYPT_MAX_PASSWORD_BYTES = 72

    # The raw client password: never stored, save() replaces it by its hash.
    password = ""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(
        NotifyAccount, on_delete=models.CASCADE, related_name="notify_clients"
    )
    name = models.CharField(max_length=200)
    username = models.CharField(
        max_length=32, unique=True, validators=[validate_username]
    )
    # Longer than every allowed crypt string: a longer column later would need a
    # new relay view, because PostgreSQL refuses to alter a column a view uses.
    password_hash = models.CharField(
        max_length=256, editable=False, validators=[validate_password_hash]
    )
    destination = models.EmailField()
    enabled = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        if not self.password and not self.password_hash:
            raise ValidationError({"password": "A new client needs a password."})
        if len(self.password.encode()) > self.BCRYPT_MAX_PASSWORD_BYTES:
            raise ValidationError(
                {
                    "password": f"At most {self.BCRYPT_MAX_PASSWORD_BYTES} bytes are allowed."
                }
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.password:
            # The plain crypt string ($2b$12$...) that exim's crypteq reads;
            # Django's make_password format would not work.
            salt = bcrypt.gensalt(CLIENT_PASSWORD_BCRYPT_COST)
            self.password_hash = bcrypt.hashpw(self.password.encode(), salt).decode()
            self.password = ""
        super().save(*args, **kwargs)
