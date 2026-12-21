# Keep the Python tag, the uv version and UV_PYTHON_DOWNLOADS equal to the
# root Dockerfile: dev and prod must run the same Python and uv.
FROM ghcr.io/astral-sh/uv:0.13.7 AS uv

FROM python:3.15-slim
COPY --from=uv /uv /uvx /bin/
# Use the image's Python: a different .python-version breaks the build
# instead of downloading another Python.
ENV UV_PYTHON_DOWNLOADS=never
RUN apt-get update \
    && apt-get install --no-install-recommends -y \
       git postgresql-client gh openssh-client \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --uid 1000 --create-home --shell /bin/bash dev
WORKDIR /workspaces/exim-notification-webui
RUN chown dev .
USER dev
ENV PATH="/workspaces/exim-notification-webui/.venv/bin:$PATH"
# Not built on the prod venv stage: uv puts the venv into the project folder,
# and in dev that is the repo mount. The compose volume at .venv is filled
# from this image and hides the host's venv.
COPY --chown=dev .python-version pyproject.toml uv.lock ./
RUN uv sync --locked
