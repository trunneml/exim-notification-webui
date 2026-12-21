import bcrypt
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from exim_notification_webui.models import NotifyAccount, NotifyClient


class NotifyClientCleanTests(SimpleTestCase):
    def test_accepts_72_bytes(self) -> None:
        notify_client = NotifyClient()
        notify_client.password = "ä" * 36

        notify_client.clean()

    def test_rejects_73_bytes(self) -> None:
        notify_client = NotifyClient()
        notify_client.password = "ä" * 36 + "x"

        with self.assertRaises(ValidationError):
            notify_client.clean()

    def test_rejects_new_client_without_password(self) -> None:
        with self.assertRaises(ValidationError):
            NotifyClient().clean()

    def test_accepts_stored_client_without_new_password(self) -> None:
        NotifyClient(password_hash="$2b$12$stored").clean()


class NotifyClientUsernameTests(SimpleTestCase):
    def test_accepts_lower_case_name(self) -> None:
        NotifyClient(username="crowdsec.webui-2").clean_fields(
            exclude=["account", "name", "destination"]
        )

    def test_rejects_upper_case(self) -> None:
        with self.assertRaises(ValidationError):
            NotifyClient(username="Printer").clean_fields(
                exclude=["account", "name", "destination"]
            )


class NotifyClientSaveTests(TestCase):
    def setUp(self) -> None:
        self.account = NotifyAccount.objects.create(name="Home")

    def test_stores_bcrypt_crypt_string_with_cost_12(self) -> None:
        notify_client = NotifyClient(account=self.account, username="printer")
        notify_client.password = "secret"

        notify_client.save()

        self.assertTrue(notify_client.password_hash.startswith("$2b$12$"))
        self.assertTrue(bcrypt.checkpw(b"secret", notify_client.password_hash.encode()))

    def test_clears_the_raw_password(self) -> None:
        notify_client = NotifyClient(account=self.account, username="printer")
        notify_client.password = "secret"

        notify_client.save()

        self.assertEqual(notify_client.password, "")

    def test_without_password_keeps_hash(self) -> None:
        notify_client = NotifyClient(account=self.account, username="printer")
        notify_client.password = "secret"
        notify_client.save()
        stored_hash = notify_client.password_hash

        notify_client.save()

        self.assertEqual(notify_client.password_hash, stored_hash)
