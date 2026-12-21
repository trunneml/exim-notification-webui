# Plan: client admin and relay view

Spec: `docs/superpowers/specs/2026-12-21-client-admin-design.md`. Branch `client-admin`; Claude commits after each step. The last commit deletes spec and plan.

## Step 1 – Models and glossary

- `pyproject.toml`: dependency `bcrypt`; mypy `files` gets `exim_notification_webui`. `uv lock`.
- `config/settings.py`: `exim_notification_webui` in `INSTALLED_APPS`.
- `exim_notification_webui/models.py`: `NotifyAccount`, `Client`, `Client.set_password`, `generate_client_password`.
- `exim_notification_webui/migrations/0001_initial.py`: `makemigrations`.
- `docs/glossary.md`: the terms of the spec.
- Remove the startapp leftovers `views.py`; `tests.py` becomes the test module.
- Tests: password hash accepted by `bcrypt.checkpw`, cost 12; generated password has 32 characters of `[a-zA-Z0-9]`.
- Commit: "Add notify accounts and clients".

## Step 2 – Admin with the client password form

- `exim_notification_webui/admin.py`: `ClientAdminForm`, `ClientAdmin`, `NotifyAccountAdmin`.
- Tests: create hashes the password and shows it once; change with an empty password keeps the hash; change with a password replaces it.
- Commit: "Manage clients in the admin".

## Step 3 – Relay view migration

- `exim_notification_webui/migrations/0002_relay_view.py`: `RunSQL` with reverse.
- Tests: the view lists only enabled clients, with the username as lower-case text.
- Commit: "Create the relay view for exim-notification-relay".

## Step 4 – Relay role in the compose example and README

- `initdb.d/relay-role.sh`; `compose.yaml`: mount it, variable `RELAY_DB_PASSWORD`.
- `README.md`: variable, relay role section (first start only, manual SQL for existing volumes and password changes).
- `.claude/backlog.md`: `max_clients`, `db-init` service, relay service in compose.
- Check: `docker compose config` parses; the shell script runs against the dev database with a throwaway role name check by `psql`.
- Commit: "Set up the relay role in the compose example".

## Step 5 – Finish

- ruff, mypy, all tests; own review; fix minors in reach.
- Delete spec and plan. Commit: "Remove the finished client admin spec and plan".
