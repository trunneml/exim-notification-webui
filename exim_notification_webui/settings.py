import string

from django.conf import settings

CLIENT_PASSWORD_ALPHABET: str = getattr(
    settings, "CLIENT_PASSWORD_ALPHABET", string.ascii_letters + string.digits
)
CLIENT_PASSWORD_LENGTH: int = getattr(settings, "CLIENT_PASSWORD_LENGTH", 32)
# Same cost as the relay's dummy hash, so a login to an unknown client takes as
# long as one to a known client.
CLIENT_PASSWORD_BCRYPT_COST: int = getattr(settings, "CLIENT_PASSWORD_BCRYPT_COST", 12)

# Lower case only, because the relay compares logins in lower case; without
# characters that look alike (0 o, 1 l i), because people type the username.
CLIENT_USERNAME_ALPHABET: str = getattr(
    settings, "CLIENT_USERNAME_ALPHABET", "23456789abcdefghjkmnpqrstuvwxyz"
)
CLIENT_USERNAME_GROUPS: int = getattr(settings, "CLIENT_USERNAME_GROUPS", 3)
CLIENT_USERNAME_GROUP_LENGTH: int = getattr(settings, "CLIENT_USERNAME_GROUP_LENGTH", 4)
