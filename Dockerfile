# Keep the Python tag, the uv version and UV_PYTHON_DOWNLOADS equal to
# .devcontainer/Dockerfile: dev and prod must run the same Python and uv.
FROM python:3.15-slim AS venv
RUN pip install --no-cache-dir uv==0.13.7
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

# Must stay the last stage: a build without --target builds this image.
FROM django AS gunicorn
USER nobody
EXPOSE 8000
# gunicorn writes its control socket into the home directory, and nobody has none.
CMD ["gunicorn", "--no-control-socket", "--bind", "0.0.0.0:8000", "config.wsgi:application"]
