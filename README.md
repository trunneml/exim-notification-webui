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

## Production images

Two images come from the `Dockerfile`:

```
docker build -t exim-notification-webui .                       # app: gunicorn on port 8000
docker build --target nginx -t exim-notification-webui-nginx .  # nginx on port 8080: /static/, proxy to the app
```

The prod compose needs:

- a service named `app` from the app image (nginx proxies to `app:8000`);
- a service from the nginx image with `depends_on: app`, because nginx does not
  start while the name `app` does not resolve;
- traefik routing to the nginx service.

`collectstatic` runs while the nginx image is built, not when a container starts.
