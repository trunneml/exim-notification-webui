from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor
from django.db.migrations.state import StateApps

# The relay refuses every login while the view lacks the column
# trusted_recipients; NULL means that a client has none. The type is text, because
# CREATE OR REPLACE VIEW cannot change the type of a column later.
ADD_TRUSTED_RECIPIENTS = """
CREATE OR REPLACE VIEW relay.relay_clients AS
    SELECT username, password_hash, destination, NULL::text AS trusted_recipients
    FROM exim_notification_webui_notifyclient
    WHERE enabled;
"""

# CREATE OR REPLACE VIEW cannot remove a column.
REMOVE_TRUSTED_RECIPIENTS = """
DROP VIEW relay.relay_clients;
CREATE VIEW relay.relay_clients AS
    SELECT username, password_hash, destination
    FROM exim_notification_webui_notifyclient
    WHERE enabled;
"""


def add_trusted_recipients(
    apps: StateApps, schema_editor: BaseDatabaseSchemaEditor
) -> None:
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(ADD_TRUSTED_RECIPIENTS)


def remove_trusted_recipients(
    apps: StateApps, schema_editor: BaseDatabaseSchemaEditor
) -> None:
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(REMOVE_TRUSTED_RECIPIENTS)


class Migration(migrations.Migration):
    dependencies = [
        ("exim_notification_webui", "0002_relay_view"),
    ]

    operations = [
        migrations.RunPython(
            code=add_trusted_recipients, reverse_code=remove_trusted_recipients
        ),
    ]
