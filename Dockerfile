FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH="/app/.venv/bin:$PATH" UV_PYTHON_DOWNLOADS=never
RUN python -m pip install --no-cache-dir uv==0.13.8
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-cache && useradd --create-home --uid 10001 copilot \
    && mkdir -p .local data/manuals && chown copilot .local data/manuals
COPY maintainiq ./maintainiq
COPY evals ./evals
USER copilot
EXPOSE 8741
HEALTHCHECK --interval=20s --timeout=5s --start-period=180s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8741/health',timeout=4)"
CMD ["sh","-c","python -m maintainiq.build --download --if-needed && exec uvicorn maintainiq.api:app --host 0.0.0.0 --port 8741"]
