# exim-notification-webui

Web UI for [exim-notification-relay](https://github.com/trunneml/exim-notification-relay).

## Getting started

`compose.yaml` runs the app, nginx and Postgres 18. It serves plain HTTP; for
HTTPS see [Reverse proxy and TLS](#reverse-proxy-and-tls).

1. Set three variables in the shell or in a `.env` file next to `compose.yaml`:

   ```
   POSTGRES_PASSWORD=choose-letters-and-digits
   DJANGO_SECRET_KEY=<output of: python3 -c "import secrets; print(secrets.token_urlsafe(50))">
   DJANGO_ALLOWED_HOSTS=localhost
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

## Configuration

The settings come from environment variables.

| Variable | Default | Meaning |
|---|---|---|
| `DJANGO_SECRET_KEY` | required | Django's secret key. It must not start with `$`: django-environ reads such a value as the name of another variable. |
| `DATABASE_URL` | required | For example `postgres://user:password@host:5432/name`. Special characters in the password must be URL-encoded (`p@ss` becomes `p%40ss`). |
| `DJANGO_ALLOWED_HOSTS` | empty | Comma-separated host names the app answers to; with the default every request gets 400. |
| `DJANGO_DEBUG` | off | Django's `DEBUG`. Never enable it in production. |
| `DJANGO_LOG_LEVEL` | `INFO` | Log level. Logs are logfmt lines on stdout; with `DJANGO_DEBUG` they are plain text. |
| `WEB_CONCURRENCY` | 1 | Number of gunicorn workers. `compose.yaml` sets 3. |
| `DJANGO_TRUST_PROXY_SSL_HEADER` | off | Trust `X-Forwarded-Proto`; see [Reverse proxy and TLS](#reverse-proxy-and-tls). |
| `POSTGRES_PASSWORD` | required | Only `compose.yaml`: the password of the database service. The compose file builds `DATABASE_URL` from it, so it must not need URL-encoding. |

## Reverse proxy and TLS

The images do not end TLS. For HTTPS put a reverse proxy in front of the nginx
image (for example Caddy, traefik, nginx or a cloud load balancer). The proxy
must

- end TLS,
- send `X-Forwarded-Proto: https` and replace any value the client sent,
- be the only way to reach the nginx image: publish neither port 8080 nor
  port 8000 to other hosts (remove `ports` from `compose.yaml`).

Then set `DJANGO_TRUST_PROXY_SSL_HEADER=1` (Django setting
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

## Development

Open the folder in VS Code and run "Dev Containers: Reopen in Container".
The container is built from `.devcontainer/Dockerfile` and starts Postgres 18
next to it. The settings come from `.devcontainer/compose.yml`.

Start the development server in the container:

```
python manage.py runserver 0.0.0.0:8000
```
