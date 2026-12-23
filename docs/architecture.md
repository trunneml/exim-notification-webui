# Architecture

Terms: see `docs/glossary.md`. Setup and operation: see `README.md`.

## Bird's-eye view

```mermaid
flowchart LR
    staff([Staff]) -->|browser| admin[webui]
    admin --> public
    relay[relay] -->|pgsql lookup<br/>role enw_relay| view

    subgraph db[PostgreSQL]
        public[(schema public<br/>app tables)]
        view[(schema relay<br/>view relay_clients)]
        public -.->|view reads| view
    end

    classDef webuiProject fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef relayProject fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    class admin webuiProject
    class relay relayProject
```

- 🟦 webui: [exim-notification-webui](https://github.com/trunneml/exim-notification-webui), this repository
- 🟧 relay: [exim-notification-relay](https://github.com/trunneml/exim-notification-relay)

Staff members manage notify accounts and notify clients in the Django admin. exim-notification-relay checks SMTP logins against the relay view and sends every mail of a notify client to its destination.

## Code map

| Path | Holds |
|---|---|
| `exim_notification_webui/` | the app: models, admin, migrations, app settings with their defaults |
| `config/` | the Django project: settings from `ENW_*` variables, logging, gunicorn |
| `docker/` | build inputs of the nginx image, the compose example and its relay role |

## Invariants

### The app contains all business logic

The project only connects the app to its environment: it maps `ENW_*` variables to Django settings. The app reads every setting it needs in `exim_notification_webui/settings.py` with its own default, so it works when the project sets nothing.

### The raw client password is never stored

`NotifyClient.password` is a plain attribute, not a field. `NotifyClient.save()` replaces it by its bcrypt hash in `NotifyClient.password_hash` and clears it. The hash is the plain crypt string (`$2b$…`) that exim's `crypteq` reads. The field accepts only bcrypt, SHA-256 and SHA-512 crypt strings, so a raw password is rejected there, too.

### Primary keys are random UUIDs, not logins

Primary keys appear in admin URLs, access logs and other tables. As random UUIDs they cannot be counted or guessed. The username is half of a login, so it is a separate field: it stays out of URLs and logs, and a new username for a notify client is a field update.

### Usernames are lower case

The relay converts every login to lower case before the lookup, so a stored upper-case name could never log in. The username validator allows only lower-case letters, digits and `. _ @ -`.

### The relay view is the contract with the relay

- The relay reads only `relay_clients` (`username`, `password_hash`, `destination` of enabled notify clients), without a schema; the relay role's search path is `relay`. The app's tables and columns can change; only the view definition follows.
- The view lives in its own schema `relay`, because rights follow the schema: default privileges make every view the app creates there readable for the relay role, and nothing in `public`. A grant per view would tie the app to a role name.
- The view runs with its owner's rights (`security_invoker` off). That is why `SELECT` on the view is enough and the relay role has no right on any table.

### PostgreSQL is required only for the relay view

The relay view migration does nothing on other databases, and its test is skipped there. `migrate` and the other tests work on SQLite, for quick local development without the devcontainer.
