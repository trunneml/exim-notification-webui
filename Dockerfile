# Keep the Python tag, the uv version and UV_PYTHON_DOWNLOADS equal to
# .devcontainer/Dockerfile: dev and prod must run the same Python and uv.
# CI reads the uv version from this line.
FROM ghcr.io/astral-sh/uv:0.13.7 AS uv

FROM python:3.15-slim AS venv
COPY --from=uv /uv /uvx /bin/
# Use the image's Python: a different .python-version breaks the build
# instead of downloading another Python. Compile now, because the user
# nobody cannot write __pycache__ at runtime.
ENV UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1
WORKDIR /app
COPY .python-version pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

FROM python:3.15-slim AS django
COPY --from=venv /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH"
WORKDIR /app
COPY manage.py ./
COPY config ./config
COPY exim_notification_webui ./exim_notification_webui
# Compile all project packages now: nobody
# cannot write __pycache__ at runtime. The venv is compiled by uv; manage.py
# runs as a script and never uses a .pyc.
RUN python -m compileall -q -x '(\.venv|manage\.py)' .

# collectstatic imports the settings, which need these two variables; it does
# not use the database.
FROM django AS static
RUN ENW_SECRET_KEY=build DATABASE_URL=sqlite://:memory: \
    python manage.py collectstatic --noinput

# Build with --target nginx. Serves /static/ and proxies the rest to the app.
FROM nginxinc/nginx-unprivileged:1.30.6-alpine AS nginx
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=static /app/staticfiles /usr/share/nginx/html/static

# Must stay the last stage: a build without --target builds this image.
FROM django AS gunicorn
USER nobody
EXPOSE 8000
CMD ["gunicorn", "--config", "config/gunicorn.conf.py", "config.wsgi:application"]
