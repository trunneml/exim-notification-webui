FROM python:3.15-slim AS deps
RUN pip install --no-cache-dir uv==0.13.7
# Use the image's Python: a different .python-version breaks the build
# instead of downloading another Python. Compile now, because the user
# nobody cannot write __pycache__ at runtime.
ENV UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1
WORKDIR /app
COPY .python-version pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

FROM deps AS dev
RUN apt-get update \
    && apt-get install --no-install-recommends -y git postgresql-client \
    && rm -rf /var/lib/apt/lists/*
RUN useradd --uid 1000 --create-home dev && chown -R dev /app
USER dev
ENV PATH="/app/.venv/bin:$PATH"
RUN uv sync --locked

# Must stay the last stage: a build without --target builds the prod image.
FROM python:3.15-slim
COPY --from=deps /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH"
USER nobody
