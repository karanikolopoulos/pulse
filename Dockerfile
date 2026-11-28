FROM python:3.12-slim
LABEL org.opencontainers.image.title="pulse"

COPY --from=ghcr.io/astral-sh/uv:0.12.19 /uv /uvx /bin/

RUN useradd --create-home --uid 1000 pulse
WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY --chown=pulse pulse ./pulse
COPY --chown=pulse pulse_ui ./pulse_ui
COPY --chown=pulse data ./data
RUN uv sync --frozen --no-dev && install -d -o pulse data/users

USER pulse
ENV PATH="/app/.venv/bin:$PATH" \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_CLIENT_TOOLBAR_MODE=minimal \
    STREAMLIT_CLIENT_SHOW_ERROR_DETAILS=type \
    STREAMLIT_SERVER_FILE_WATCHER_TYPE=none \
    STREAMLIT_SERVER_XSRF_COOKIE_SAME_SITE=none

EXPOSE 8501
CMD ["pulse"]
