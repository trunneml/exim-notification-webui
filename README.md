# exim-notification-webui

Web UI for [exim-notification-relay](https://github.com/trunneml/exim-notification-relay).

## Development

Open the folder in VS Code and run "Dev Containers: Reopen in Container".
The container is built from `.devcontainer/Dockerfile` and starts
Postgres 18 next to it.

Start the development server in the container:

```
python manage.py runserver 0.0.0.0:8000
```

The settings come from environment variables (see `.devcontainer/compose.yml`).
Special characters in the password of `DATABASE_URL` must be URL-encoded
(`p@ss` becomes `p%40ss`).
`DJANGO_SECRET_KEY` must not start with `$`: django-environ reads such a value
as the name of another variable.

## Production images

Two images come from the `Dockerfile`:

```
docker build -t exim-notification-webui .                       # app: gunicorn on port 8000
docker build --target nginx -t exim-notification-webui-nginx .  # nginx on port 8080: /static/, proxy to the app
```

`compose.yaml` is an example that runs both images with Postgres 18:

```
POSTGRES_PASSWORD=… DJANGO_SECRET_KEY=… DJANGO_ALLOWED_HOSTS=… docker compose up -d --build
```

The variables can also stand in `.env` (git-ignored). The example publishes
nginx on port 8080; behind traefik, remove `ports` and route to the nginx
service instead.

`collectstatic` runs while the nginx image is built, not when a container starts.

Behind traefik, Django treats a request as HTTPS when `X-Forwarded-Proto` is
`https` (`SECURE_PROXY_SSL_HEADER`). The `/admin/` login needs this: without it
the CSRF origin check fails with 403. Django believes that header from every
client that connects, so only traefik may reach the nginx service; do not
publish the nginx or app ports to other hosts. The example `compose.yaml`
publishes 8080 for testing only.

Optional variables of the app image:

- `DJANGO_LOG_LEVEL`: log level, default `INFO`. Logs are logfmt on stdout; with
  `DJANGO_DEBUG` they are plain text.
- `WEB_CONCURRENCY`: number of gunicorn workers, default 1.
