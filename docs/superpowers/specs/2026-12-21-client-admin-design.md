# Client admin: notify accounts, clients and the relay view

Covers Order 1 and 2 of `requirements.md`: the models, the Django admin, the database view for exim-notification-relay and the compose example.

Steps, in this order:

- Step 1 – Models and glossary.
- Step 2 – Admin with the client password form.
- Step 3 – Relay view migration.
- Step 4 – Relay role in the compose example and README.

## Intent

Staff members create clients (SMTP logins) for their devices in the Django admin. exim-notification-relay reads the enabled clients from a PostgreSQL view and checks the SMTP AUTH password against a bcrypt hash.

## Goals

- `NotifyAccount` and `Client` can be created, changed and deleted in `/admin/`.
- A new client gets a UUID username and a random 32-character password; the admin shows the password once after save.
- Only the bcrypt hash is stored; the password can be replaced, never shown again.
- `relay.client` returns `username, password_hash, destination` of every enabled client.
- In the compose example the role `enw_relay` can read `relay.client` and nothing else.

## Non-goals

- No permissions per notify account (Order 3, django-guardian), no allauth (Order 4–6).
- No `max_clients` (after allauth and guardian).
- No relay service in `compose.yaml`: its pgsql lookup is not finished yet.
- No automatic update of the relay role password (`db-init` service): backlog.
- No separate UI: the Django admin is enough.

## Data model

```
NotifyAccount                 1 ──── n   Client
  name   CharField                         account        FK NotifyAccount, on_delete=CASCADE
                                           name           CharField
                                           username       UUIDField, default uuid4, unique, editable=False
                                           password_hash  CharField(60)
                                           destination    EmailField
                                           enabled        BooleanField, default True
```

- `username` is a UUID so that guessing logins on the relay is hard.
- `Client.set_password(raw)` stores `bcrypt.hashpw(raw, bcrypt.gensalt(12))` as the plain crypt string (`$2b$12$…`).
  - Not Django's `make_password`: its `bcrypt$…` format is unreadable for exim `crypteq`.
  - Cost 12 matches the relay's dummy hash for unknown users, so a login takes the same time whether the user exists or not.
  - `$2b$` versus the relay's `$2y$`: same algorithm, `crypt()` accepts both.
- Package `bcrypt` (pyca). Not passlib: unmaintained and broken with bcrypt ≥ 4.1.
- `generate_client_password()`: module-level, `secrets.choice` over `[a-zA-Z0-9]`, 32 characters.

## Admin

```
ClientAdminForm(ModelForm)
  password  CharField
              create: required, initial = generate_client_password()
              change: optional, empty = keep the hash
  save()    if password: client.set_password(password)

ClientAdmin.save_model   after save with a password: messages.success shows it once
```

- The password stays editable, so the user can enter their own.
- The message repeats the password because the form field is gone after the redirect.
- `NotifyAccountAdmin`: plain, `list_display = name`. No client inline: the password form and message live in `ClientAdmin`.
- `ClientAdmin`: `list_display = name, account, destination, enabled`, `list_filter = account, enabled`, `readonly_fields = username`.

## Relay view

Migration `0002_relay_view`, `RunSQL` with reverse:

```sql
CREATE SCHEMA IF NOT EXISTS relay;
CREATE VIEW relay.client AS
  SELECT lower(username::text) AS username, password_hash, destination
  FROM exim_notification_webui_client
  WHERE enabled;
-- reverse
DROP VIEW relay.client;
```

- Own schema `relay`: the relay role sees only this schema, the Django tables stay in `public`.
- `CREATE SCHEMA IF NOT EXISTS`: test databases and databases without the role setup work too.
- `lower()`: exim compares the username as text; the UUID text is lower case already, `lower` makes the contract explicit.
- A later migration that alters a column used by the view drops and re-creates the view in the same migration (PostgreSQL refuses the `ALTER` otherwise).

## Relay role (compose example)

`initdb.d/relay-role.sh`, mounted into `/docker-entrypoint-initdb.d/` of `db`; runs on the first start (empty volume):

```sql
CREATE ROLE enw_relay LOGIN PASSWORD :'relay_password';   -- from $RELAY_DB_PASSWORD
CREATE SCHEMA relay AUTHORIZATION enw;
GRANT USAGE ON SCHEMA relay TO enw_relay;
ALTER DEFAULT PRIVILEGES FOR ROLE enw IN SCHEMA relay GRANT SELECT ON TABLES TO enw_relay;
```

- `.sh` instead of `.sql`: the password comes from an environment variable (`psql -v`).
- Default privileges grant `SELECT` on every view `enw` creates in `relay`, also a re-created one. Django knows no role name; the migration has no `GRANT`.
- `SELECT` on the view is enough: the view owner reads the table.
- `RELAY_DB_PASSWORD` is a new required variable in `compose.yaml`.
- README: the script runs only on an empty volume; for an existing volume or a password change run the SQL by hand (`ALTER ROLE enw_relay PASSWORD '…'`). Production (Ansible) runs the same SQL.

## Glossary

New `docs/glossary.md`: notify account (`NotifyAccount`), client (`Client`), client password, destination, enabled, relay view (`relay.client`), relay role (`enw_relay`).

## Tests

One line: `set_password` produces a hash that `bcrypt.checkpw` accepts; the admin form hashes on create and keeps the hash on an empty change; `relay.client` lists only enabled clients with lower-case usernames.

## Later steps

Into `.claude/backlog.md`: `max_clients`, `db-init` service for the relay role, relay service in `compose.yaml`.
