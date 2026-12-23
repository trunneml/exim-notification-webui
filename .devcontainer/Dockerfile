# Keep the Python tag, the uv version and UV_PYTHON_DOWNLOADS equal to the
# root Dockerfile: dev and prod must run the same Python and uv. The same
# holds for the Node tag once the root Dockerfile builds the UI.
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

# Debian's Node is too old for the Mermaid CLI.
FROM node:26-slim AS node

FROM python:3.15-slim
COPY --from=uv /uv /uvx /bin/
# Use the image's Python: a different .python-version breaks the build
# instead of downloading another Python.
ENV UV_PYTHON_DOWNLOADS=never
RUN apt-get update \
    && apt-get install --no-install-recommends -y \
       git postgresql-client gh openssh-client chromium \
       curl fd-find file jq less patch sqlite3 tree unzip xz-utils \
    && rm -rf /var/lib/apt/lists/*
# Debian names the command fdfind, because another package has an fd.
RUN ln -s /usr/bin/fdfind /usr/local/bin/fd
COPY --from=node /usr/local/bin/node /usr/local/bin/
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
# The Mermaid CLI (npx mmdc) uses Debian's Chromium. Its sandbox does not
# start in an unprivileged container.
RUN echo 'export CHROMIUM_FLAGS="$CHROMIUM_FLAGS --no-sandbox"' > /etc/chromium.d/no-sandbox
ENV PUPPETEER_SKIP_DOWNLOAD=1 \
    PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium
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
# Owned by dev, so the compose volume at node_modules is writable for npm ci.
RUN mkdir node_modules
