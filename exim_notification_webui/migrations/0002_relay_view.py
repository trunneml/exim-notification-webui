from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor
from django.db.migrations.state import StateApps

# The relay role can read only the schema `relay`; see "Relay role" in README.md.
# A later migration that alters a column used here must drop and re-create the
# view, because PostgreSQL refuses to alter such a column.
CREATE_RELAY_VIEW = """
CREATE SCHEMA IF NOT EXISTS relay;
CREATE VIEW relay.relay_clients AS
    SELECT username, password_hash, destination
    FROM exim_notification_webui_notifyclient
    WHERE enabled;
"""

DROP_RELAY_VIEW = "DROP VIEW relay.relay_clients;"


# The relay reads only from PostgreSQL; other databases (SQLite for local
# development) get no relay view.
def create_relay_view(apps: StateApps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(CREATE_RELAY_VIEW)


def drop_relay_view(apps: StateApps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(DROP_RELAY_VIEW)


class Migration(migrations.Migration):
    dependencies = [
        ("exim_notification_webui", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_relay_view, drop_relay_view),
    ]
