# exim-notification-webui

Web UI for [exim-notification-relay](https://github.com/trunneml/exim-notification-relay),
an SMTP relay for notification mails from servers, routers and web apps: every
mail of a client goes to one configured mailbox, whatever recipient the client
sets. Clients need no real mailbox, a leaked client password reaches only one
admin mailbox, and only the relay holds the credentials of your mail provider.
The relay can read its SMTP logins and client information from multiple
sources. With this web UI they live in PostgreSQL, and users create new SMTP
clients on demand.

Users configure the notify SMTP clients. The relay checks each SMTP client
login against a database view and sends every mail of a notify client to its
defined destination. For more information see:
[exim-notification-relay](https://github.com/trunneml/exim-notification-relay)

## Overview

```mermaid
---
config:
  flowchart:
    wrappingWidth: 300
---
flowchart TB
    smtpClient([SMTP client]) -->|SMTP AUTH| relay[relay]
    user([User]) -->|browser| webui[webui]
    relay -->|<small><i>role enw_relay</i></small><br/><b>readonly</b>| view
    webui --->|<small><i>role enw</i></small><br/>read / write| public

    subgraph db[PostgreSQL]
        view[(<small><i>schema relay</i></small><br/>view relay_clients)]
        public[(<small><i>schema public</i></small><br/>app tables)]
        view -.->|read| public
    end

    classDef webuiProject fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef relayProject fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    class webui webuiProject
    class relay relayProject
```

- 🟦 webui: [exim-notification-webui](https://github.com/trunneml/exim-notification-webui), this repository
- 🟧 relay: [exim-notification-relay](https://github.com/trunneml/exim-notification-relay)

The relay reads the enabled notify clients from the view `relay_clients`
(columns `username`, `password_hash`, `destination`, `trusted_recipients`) in the
schema `relay`. `trusted_recipients` is always NULL: no client has any.
It logs in as the role `enw_relay`, which can read only the views in that
schema, not the tables of the app. The role's search path is `relay`, so the
relay's query names the view without a schema.
The view exists only on PostgreSQL; with SQLite (local development) the
migration leaves it out.

## Getting started

[`docker/compose.yaml`](docker/compose.yaml) runs the app, nginx and Postgres 18.
It serves plain HTTP; for HTTPS see [Reverse proxy and TLS](#reverse-proxy-and-tls).
Run all `docker compose` commands in the folder `docker/`.

1. Copy [`docker/.env.example`](docker/.env.example) to `.env` and fill in
   its four variables (or set them in the shell):

   ```
   cp .env.example .env
   ```

2. Build and start:

   ```
   docker compose up -d --build
   ```

3. Create the database tables and an administrator:

   ```
   docker compose exec app python manage.py migrate
   docker compose exec app python manage.py createsuperuser
   ```

4. Open <http://localhost:8080/admin/>.

## Import from a relay clients file

The clients of an existing exim-notification-relay keep their usernames and
passwords. Create a notify account in the admin, open it, and copy its UUID from
the URL (`/admin/exim_notification_webui/notifyaccount/<uuid>/change/`). Then run
in the folder `docker/`:

```
docker compose exec -T app python manage.py import_relay_clients - --account <uuid> < clients
```

Without Docker, give the path of the file instead of `-`.

- Every line `username:password-hash:destination[:trusted-recipients]` becomes an
  enabled notify client; blank lines and lines that start with `#` are skipped.
- Trusted recipients are not imported: the command names every client that has
  some, and all mails of these clients go to the destination.
- Usernames are converted to lower case. They have at most 32 characters: letters,
  digits and `. _ @ -`.
- The password hash is a bcrypt, SHA-256 or SHA-512 crypt string.
- If a line is not valid or its username exists already, nothing is imported and
  the command lists every such line.

## Configuration

The settings come from environment variables.

| Variable | Default | Meaning |
|---|---|---|
| `ENW_SECRET_KEY` | required | Django's secret key. It must not start with `$`: django-environ reads such a value as the name of another variable. |
| `DATABASE_URL` | required | For example `postgres://user:password@host:5432/name`. Special characters in the password must be URL-encoded (`p@ss` becomes `p%40ss`). |
| `ENW_ALLOWED_HOSTS` | empty | Comma-separated host names the app answers to; with the default every request gets 400. |
| `ENW_DEBUG` | off | Django's `DEBUG`. Never enable it in production. |
| `ENW_LOG_LEVEL` | `INFO` | Log level. Logs are logfmt lines on stdout; with `ENW_DEBUG` they are plain text. |
| `WEB_CONCURRENCY` | 1 | Number of gunicorn workers. `compose.yaml` sets 3. |
| `ENW_CLIENT_PASSWORD_LENGTH` | 32 | Length of the generated client password. At most 72: bcrypt reads no more. |
| `ENW_CLIENT_PASSWORD_BCRYPT_COST` | 12 | bcrypt cost of the client password hash, 4 to 31. Keep it equal to the cost of exim-notification-relay's dummy hash. |
| `ENW_TRUST_PROXY_SSL_HEADER` | off | Trust `X-Forwarded-Proto`; see [Reverse proxy and TLS](#reverse-proxy-and-tls). |
| `POSTGRES_PASSWORD` | required | Only `compose.yaml`: the password of the database service. The compose file builds `DATABASE_URL` from it, so it must not need URL-encoding. |
| `RELAY_DB_PASSWORD` | required | Only `compose.yaml`: the password of the relay role, see [Relay role](#relay-role). |

## Reverse proxy and TLS

The images do not end TLS. For HTTPS put a reverse proxy in front of the nginx
image (for example Caddy, traefik, nginx or a cloud load balancer). The proxy
must

- end TLS,
- send `X-Forwarded-Proto: https` and replace any value the client sent,
- be the only way to reach the nginx image: publish neither port 8080 nor
  port 8000 to other hosts (remove `ports` from `compose.yaml`).

Then set `ENW_TRUST_PROXY_SSL_HEADER=1` (Django setting
[`SECURE_PROXY_SSL_HEADER`](https://docs.djangoproject.com/en/stable/ref/settings/#secure-proxy-ssl-header)).
Without it the login on `/admin/` fails with 403 ("Origin checking failed").

Warning: Django believes this header from every client that connects. Enable it
only when the proxy is the single way in.

## Images

Two images come from the `Dockerfile`:

```
docker build -t exim-notification-webui .                       # app: gunicorn on port 8000
docker build --target nginx -t exim-notification-webui-nginx .  # nginx on port 8080: /static/, proxy to the app
```

- nginx proxies to the host name `app`: name the app service `app`.
- nginx resolves that name once, at start. `compose.yaml` therefore restarts nginx
  whenever the app service is recreated (`depends_on` with `restart: true`).
- `collectstatic` runs while the nginx image is built, not when a container starts.

## Relay role

exim-notification-relay logs in as the role `enw_relay`, see [Overview](#overview).
In `compose.yaml` the script [`docker/initdb.d/00-relay-role.sql`](docker/initdb.d/00-relay-role.sql)
creates the role on the first start of the database. For an existing database, or in another deployment, run its SQL once as the database owner. To change the password later:

```
docker compose exec db psql -U enw -c "ALTER ROLE enw_relay PASSWORD 'new-password'"
```

## Development

Open the folder in VS Code and run "Dev Containers: Reopen in Container".
The container is built from `.devcontainer/Dockerfile` and starts Postgres 18
next to it. The settings come from `.devcontainer/compose.yml`.

Start the development server in the container:

```
python manage.py runserver 0.0.0.0:8000
```

## License

Apache License 2.0, see [LICENSE](LICENSE).
