# exim-notification-webui

Web UI for [exim-notification-relay](https://github.com/trunneml/exim-notification-relay).

## Development

Open the folder in VS Code and run "Dev Containers: Reopen in Container".
The container is built from the `dev` stage of the `Dockerfile` and starts
Postgres 18 next to it.

Start the development server in the container:

```
python manage.py runserver 0.0.0.0:8000
```

The settings come from environment variables (see `.devcontainer/compose.yml`).
Special characters in the password of `DATABASE_URL` must be URL-encoded
(`p@ss` becomes `p%40ss`).
