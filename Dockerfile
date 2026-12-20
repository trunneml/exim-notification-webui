FROM python:3.15-slim AS base
RUN pip install --no-cache-dir uv==0.13.7
# Use the image's Python: a different .python-version breaks the build
# instead of downloading another Python. Compile now, because the user
# nobody cannot write __pycache__ at runtime.
ENV UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1

FROM base AS deps
WORKDIR /app
COPY .python-version pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

# Not built on deps: uv puts the venv into the project folder, and in dev that
# is the repo mount. The compose volume at .venv is filled from this image and
# hides the host's venv.
FROM base AS dev
RUN apt-get update \
    && apt-get install --no-install-recommends -y \
       git postgresql-client gh openssh-client \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --uid 1000 --create-home --shell /bin/bash dev
WORKDIR /workspaces/exim-notification-webui
RUN chown dev .
USER dev
ENV PATH="/workspaces/exim-notification-webui/.venv/bin:$PATH"
COPY --chown=dev .python-version pyproject.toml uv.lock ./
RUN uv sync --locked

# Must stay the last stage: a build without --target builds the prod image.
FROM python:3.15-slim
COPY --from=deps /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH"
WORKDIR /app
COPY manage.py ./
COPY config ./config
USER nobody
EXPOSE 8000
# gunicorn writes its control socket into the home directory, and nobody has none.
CMD ["gunicorn", "--no-control-socket", "--bind", "0.0.0.0:8000", "config.wsgi:application"]
