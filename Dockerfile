FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

# Install dependencies first so Docker can cache this layer between code changes
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY README.md ./
COPY src ./src
RUN uv sync --locked --no-dev

# Run as a non-root user
RUN useradd --create-home app && chown -R app /app
USER app

ENV MCP_TRANSPORT=http PORT=8000
EXPOSE 8000
CMD ["uv", "run", "--no-sync", "python", "-m", "multi_inbox_mcp.server"]
