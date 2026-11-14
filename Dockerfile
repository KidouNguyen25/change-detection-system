FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml uv.lock* ./
RUN uv sync --no-install-project --no-dev --extra earth-engine
COPY cds ./cds
COPY web ./web
COPY docker/entrypoint.sh /app/docker/entrypoint.sh
RUN chmod +x /app/docker/entrypoint.sh
RUN uv sync --no-dev --extra earth-engine
EXPOSE 8765
ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["uv", "run", "cds", "serve", "--host", "0.0.0.0"]
