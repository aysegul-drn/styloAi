FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Apply OS security updates, install minimal runtime shared libs, and create non-root user
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
        curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 stylo \
    && useradd --uid 10001 --gid stylo --shell /usr/sbin/nologin --create-home stylo

COPY pyproject.toml ./
RUN python -m pip install --upgrade "pip>=24.2" "setuptools>=75.0" "wheel>=0.44" \
    && python -m pip install "."

COPY --chown=stylo:stylo app ./app
COPY --chown=stylo:stylo alembic ./alembic
COPY --chown=stylo:stylo alembic.ini ./alembic.ini

USER stylo

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl --fail --silent http://127.0.0.1:8000/health/live || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
