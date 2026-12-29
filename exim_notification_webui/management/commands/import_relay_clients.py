import sys
import uuid
from collections.abc import Iterable
from pathlib import Path
from typing import Any, NamedTuple, Self, TextIO

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from exim_notification_webui.models import NotifyAccount, NotifyClient


class RelayClient(NamedTuple):
    username: str
    password_hash: str
    destination: str
    trusted_recipients: str

    @classmethod
    def parse(cls, line: str) -> Self:
        """Read one line of a relay clients file."""
        try:
            username, password_hash, destination, *optional = line.split(":")
            [trusted_recipients] = optional or [""]
        except ValueError:
            raise ValidationError(
                {
                    "format": "Expected "
                    "username:password-hash:destination[:trusted-recipients]."
                }
            ) from None
        return cls(
            username=username.strip().lower(),
            password_hash=password_hash.strip(),
            destination=destination.strip(),
            trusted_recipients=trusted_recipients.strip(),
        )


class Command(BaseCommand):
    help = "Import the clients file of exim-notification-relay into a notify account."
    # Options that only call_command() can set.
    stealth_options = ("stdin",)

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "clients_file", help="path of the relay clients file, or - for stdin"
        )
        parser.add_argument(
            "--account",
            type=uuid.UUID,
            required=True,
            help="UUID of the notify account, from its URL in the admin",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        account = self.find_account(options["account"])
        lines = self.read_lines(
            options["clients_file"], options.get("stdin") or sys.stdin
        )
        count = self.import_lines(account, lines)
        self.stdout.write(f"Notify clients imported into {account}: {count}")

    def find_account(self, account_id: uuid.UUID) -> NotifyAccount:
        try:
            return NotifyAccount.objects.get(pk=account_id)
        except NotifyAccount.DoesNotExist:
            raise CommandError(
                f"No notify account has the UUID {account_id}."
            ) from None

    def read_lines(self, clients_file: str, stdin: TextIO) -> list[str]:
        if clients_file == "-" and stdin.isatty():
            raise CommandError("Redirect the relay clients file to stdin: < clients")
        try:
            if clients_file == "-":
                return stdin.read().splitlines()
            return Path(clients_file).read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as error:
            raise CommandError(f"Cannot read {clients_file}: {error}") from error

    @transaction.atomic
    def import_lines(self, account: NotifyAccount, lines: Iterable[str]) -> int:
        count = 0
        errors = []
        for number, line in enumerate(lines, start=1):
            if not line.strip() or line.startswith("#"):
                continue
            try:
                self.import_line(account, line)
                count += 1
            except ValidationError as error:
                errors += [
                    f"line {number}: {field}: {' '.join(messages)}"
                    for field, messages in error.message_dict.items()
                ]
        if errors:
            raise CommandError("\n".join(["Nothing was imported.", *errors]))
        return count

    def import_line(self, account: NotifyAccount, line: str) -> None:
        relay_client = RelayClient.parse(line)
        notify_client = NotifyClient(
            account=account,
            name=relay_client.username,
            username=relay_client.username,
            password_hash=relay_client.password_hash,
            destination=relay_client.destination,
        )
        notify_client.full_clean()
        # Saved line by line, so full_clean() finds a username that is twice in
        # the file.
        notify_client.save()
        if relay_client.trusted_recipients:
            self.stderr.write(
                f"{notify_client}: trusted recipients are not imported",
                self.style.WARNING,
            )
