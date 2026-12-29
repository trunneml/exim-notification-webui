import io
import tempfile
import uuid
from pathlib import Path
from unittest import skipUnless

import bcrypt
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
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


class ImportRelayClientsTests(TestCase):
    PASSWORD_HASH = "$2y$12$" + "d" * 53

    def setUp(self) -> None:
        self.account = NotifyAccount.objects.create(name="Home")
        self.stderr = io.StringIO()

    def test_imports_notify_client(self) -> None:
        output = self.import_lines(f"printer:{self.PASSWORD_HASH}:me@example.org")

        notify_client = NotifyClient.objects.get()
        self.assertEqual(notify_client.account, self.account)
        self.assertEqual(notify_client.name, "printer")
        self.assertEqual(notify_client.username, "printer")
        self.assertEqual(notify_client.password_hash, self.PASSWORD_HASH)
        self.assertEqual(notify_client.destination, "me@example.org")
        self.assertTrue(notify_client.enabled)
        self.assertEqual(output, "Notify clients imported into Home: 1\n")

    def test_reads_a_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            clients_file = Path(folder, "clients")
            clients_file.write_text(f"printer:{self.PASSWORD_HASH}:me@example.org\n")

            self.call(str(clients_file))

        self.assertTrue(NotifyClient.objects.filter(username="printer").exists())

    def test_skips_comments_and_blank_lines(self) -> None:
        self.import_lines(
            "# printers", "", f"printer:{self.PASSWORD_HASH}:me@example.org", "  "
        )

        self.assertEqual(NotifyClient.objects.count(), 1)

    def test_converts_username_to_lower_case(self) -> None:
        self.import_lines(f"Printer:{self.PASSWORD_HASH}:me@example.org")

        self.assertEqual(NotifyClient.objects.get().username, "printer")

    def test_warns_about_trusted_recipients(self) -> None:
        self.import_lines(
            f"webapp:{self.PASSWORD_HASH}:me@example.org:friend@example.com,*.example.org",
            f"printer:{self.PASSWORD_HASH}:me@example.org:",
        )

        notify_client = NotifyClient.objects.get(username="webapp")
        self.assertEqual(notify_client.destination, "me@example.org")
        self.assertTrue(NotifyClient.objects.filter(username="printer").exists())
        self.assertEqual(
            self.stderr.getvalue(), "webapp: trusted recipients are not imported\n"
        )

    def test_reports_every_bad_line_and_saves_nothing(self) -> None:
        with self.assertRaises(CommandError) as caught:
            self.import_lines(
                f"good:{self.PASSWORD_HASH}:me@example.org",
                f"no-destination:{self.PASSWORD_HASH}",
                f"bad-destination:{self.PASSWORD_HASH}:admin",
                f"{'x' * 33}:{self.PASSWORD_HASH}:me@example.org",
                "raw:s3cret:me@example.org",
                f"GOOD:{self.PASSWORD_HASH}:me@example.org",
                f"five-fields:{self.PASSWORD_HASH}:me@example.org:example.org:x",
            )

        message = str(caught.exception)
        self.assertNotIn("line 1:", message)
        self.assertIn("line 2: format:", message)
        self.assertIn("line 3: destination:", message)
        self.assertIn("line 4: username:", message)
        self.assertIn("line 5: password_hash:", message)
        self.assertIn("line 6: username:", message)
        self.assertIn("line 7: format:", message)
        self.assertNotIn("s3cret", message)
        self.assertFalse(NotifyClient.objects.exists())

    def test_rejects_existing_username(self) -> None:
        line = f"printer:{self.PASSWORD_HASH}:me@example.org"
        self.import_lines(line)

        with self.assertRaisesMessage(CommandError, "line 1: username:"):
            self.import_lines(line)

    def test_rejects_unknown_account(self) -> None:
        with self.assertRaisesMessage(CommandError, "No notify account"):
            self.call("-", account=uuid.uuid4())

    def test_rejects_missing_file(self) -> None:
        with self.assertRaisesMessage(CommandError, "Cannot read"):
            self.call("/nonexistent/clients")

    def test_rejects_terminal_as_stdin(self) -> None:
        class Terminal(io.StringIO):
            def isatty(self) -> bool:
                return True

        with self.assertRaisesMessage(CommandError, "< clients"):
            self.call("-", stdin=Terminal())

    def import_lines(self, *lines: str) -> str:
        return self.call("-", stdin=io.StringIO("\n".join(lines)))

    def call(
        self,
        clients_file: str,
        account: uuid.UUID | None = None,
        stdin: io.StringIO | None = None,
    ) -> str:
        stdout = io.StringIO()
        call_command(
            "import_relay_clients",
            clients_file,
            account=account or self.account.pk,
            stdin=stdin or io.StringIO(),
            stdout=stdout,
            stderr=self.stderr,
        )
        return stdout.getvalue()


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

    def test_lists_no_trusted_recipients(self) -> None:
        account = NotifyAccount.objects.create(name="Home")
        NotifyClient.objects.create(
            account=account, username="on", destination="on@example.org"
        )

        with connection.cursor() as cursor:
            cursor.execute("SELECT trusted_recipients FROM relay.relay_clients")
            rows = cursor.fetchall()

        self.assertEqual(rows, [(None,)])
