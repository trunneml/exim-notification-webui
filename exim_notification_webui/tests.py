from unittest import skipUnless

import bcrypt
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import connection
from django.http.response import HttpResponseBase
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from exim_notification_webui.admin import NotifyClientAdminForm
from exim_notification_webui.models import NotifyAccount, NotifyClient
from exim_notification_webui.settings import (
    CLIENT_PASSWORD_ALPHABET,
    CLIENT_USERNAME_ALPHABET,
)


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


class NotifyClientPasswordHashTests(SimpleTestCase):
    def test_accepts_crypt_strings_of_exim(self) -> None:
        salt, digest_43, digest_86 = "s" * 16, "d" * 43, "d" * 86
        crypt_strings = [
            "$2a$12$" + "d" * 53,
            "$2b$04$" + "d" * 53,
            "$2y$31$" + "d" * 53,
            f"$5${salt}${digest_43}",
            f"$5$rounds=999999999${salt}${digest_43}",
            f"$6${salt}${digest_86}",
            f"$6$rounds=999999999${salt}${digest_86}",
        ]
        for crypt_string in crypt_strings:
            with self.subTest(crypt_string):
                self.clean_password_hash(crypt_string)

    def test_rejects_other_text(self) -> None:
        other_texts = [
            "raw-password",
            "thirteenchars",  # the length of a DES crypt string
            "$1$saltsalt$" + "d" * 22,
            "$2b$32$" + "d" * 53,
            "$2b$12$" + "d" * 52,
            "$2b$12$" + "d" * 53 + "\n",
            "$5$salt$" + "d" * 42,
            "$6$salt$" + "d" * 43,
        ]
        for other_text in other_texts:
            with self.subTest(other_text), self.assertRaises(ValidationError):
                self.clean_password_hash(other_text)

    def clean_password_hash(self, password_hash: str) -> None:
        NotifyClient(password_hash=password_hash).clean_fields(
            exclude=["account", "name", "username", "destination"]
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


class NotifyClientAdminFormGenerateTests(SimpleTestCase):
    def test_password_has_32_letters_and_digits(self) -> None:
        password = NotifyClientAdminForm.generate_password()

        self.assertEqual(len(password), 32)
        self.assertTrue(set(password) <= set(CLIENT_PASSWORD_ALPHABET))

    def test_password_differs_each_time(self) -> None:
        self.assertNotEqual(
            NotifyClientAdminForm.generate_password(),
            NotifyClientAdminForm.generate_password(),
        )

    def test_username_has_3_groups_of_4_unambiguous_characters(self) -> None:
        groups = NotifyClientAdminForm.generate_username().split("-")

        self.assertEqual([len(group) for group in groups], [4, 4, 4])
        self.assertTrue(set("".join(groups)) <= set(CLIENT_USERNAME_ALPHABET))


class NotifyClientAdminTests(TestCase):
    def setUp(self) -> None:
        admin_user = User.objects.create_superuser("admin", password="unused")
        self.client.force_login(admin_user)
        self.account = NotifyAccount.objects.create(name="Home")

    def post_notify_client(
        self, url: str, password: str, username: str = "printer"
    ) -> HttpResponseBase:
        data = {
            "account": self.account.pk,
            "name": "Printer",
            "username": username,
            "destination": "me@example.org",
            "enabled": "on",
            "password": password,
        }
        return self.client.post(url, data, follow=True)

    def test_add_hashes_password_and_shows_it_once(self) -> None:
        response = self.post_notify_client(self.add_url(), "s3cret")

        notify_client = NotifyClient.objects.get()
        self.assertTrue(bcrypt.checkpw(b"s3cret", notify_client.password_hash.encode()))
        self.assertContains(response, "username printer, password s3cret")

    def test_add_form_suggests_username_and_password(self) -> None:
        response = self.client.get(self.add_url())

        form = response.context["adminform"].form
        self.assertEqual(len(form["username"].value()), 14)
        self.assertEqual(len(form["password"].value()), 32)

    def test_change_with_empty_password_keeps_hash(self) -> None:
        notify_client = self.create_notify_client("old")

        response = self.post_notify_client(self.change_url(notify_client), "")

        notify_client.refresh_from_db()
        self.assertTrue(bcrypt.checkpw(b"old", notify_client.password_hash.encode()))
        self.assertNotContains(response, "is not shown again")

    def test_change_with_password_replaces_hash(self) -> None:
        notify_client = self.create_notify_client("old")

        self.post_notify_client(self.change_url(notify_client), "new")

        notify_client.refresh_from_db()
        self.assertTrue(bcrypt.checkpw(b"new", notify_client.password_hash.encode()))

    def test_rejects_password_longer_than_72_bytes(self) -> None:
        response = self.post_notify_client(self.add_url(), "x" * 73)

        self.assertFalse(NotifyClient.objects.exists())
        self.assertContains(response, "At most 72 bytes")

    def test_rejects_upper_case_username(self) -> None:
        response = self.post_notify_client(self.add_url(), "s3cret", "Printer")

        self.assertFalse(NotifyClient.objects.exists())
        self.assertContains(response, "Only lower-case letters")

    def create_notify_client(self, password: str) -> NotifyClient:
        notify_client = NotifyClient(
            account=self.account,
            name="Printer",
            username="printer",
            destination="me@example.org",
        )
        notify_client.password = password
        notify_client.save()
        return notify_client

    def add_url(self) -> str:
        return reverse("admin:exim_notification_webui_notifyclient_add")

    def change_url(self, notify_client: NotifyClient) -> str:
        return reverse(
            "admin:exim_notification_webui_notifyclient_change",
            args=[notify_client.pk],
        )


@skipUnless(connection.vendor == "postgresql", "the relay view is PostgreSQL only")
class RelayViewTests(TestCase):
    def test_lists_only_enabled_clients(self) -> None:
        account = NotifyAccount.objects.create(name="Home")
        NotifyClient.objects.create(
            account=account, username="on", destination="on@example.org"
        )
        NotifyClient.objects.create(
            account=account,
            username="off",
            destination="off@example.org",
            enabled=False,
        )

        with connection.cursor() as cursor:
            cursor.execute("SELECT username, destination FROM relay.relay_clients")
            rows = cursor.fetchall()

        self.assertEqual(rows, [("on", "on@example.org")])
