# ──────────────────────────────────────────────────────────────
# Multi-stage production-grade Dockerfile for the Django backend
# ──────────────────────────────────────────────────────────────

# ── Stage 1: builder ──────────────────────────────────────────
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY requirements/ ./requirements/
RUN pip install --upgrade pip wheel \
 && pip wheel --wheel-dir /build/wheels -r requirements/production.txt

# Download spaCy model in builder so it lands in the final image
RUN pip install spacy==3.7.5 \
 && python -m spacy download en_core_web_lg --direct \
 && cp -r $(python -c "import en_core_web_lg, os; print(os.path.dirname(en_core_web_lg.__file__))") /build/spacy_model

# ── Stage 2: runtime ──────────────────────────────────────────
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

# Runtime libs only
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 libmagic1 curl tini \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd -r app && useradd -r -g app -d /app -s /sbin/nologin app

WORKDIR /app

# Install Python deps from prebuilt wheels
COPY --from=builder /build/wheels /wheels
COPY --from=builder /build/requirements ./requirements
RUN pip install --no-index --find-links /wheels -r requirements/production.txt \
 && rm -rf /wheels

# Copy spaCy model
COPY --from=builder /build/spacy_model /usr/local/lib/python3.11/site-packages/en_core_web_lg

# Copy app source
COPY --chown=app:app . /app/

# Collect static (no-op if not configured)
RUN python manage.py collectstatic --noinput || true

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -fsS http://localhost:8000/health/ || exit 1

ENTRYPOINT ["/usr/bin/tini", "--"]

# Default = gunicorn; overridable for celery workers
CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "4", \
     "--worker-class", "gevent", \
     "--worker-connections", "1000", \
     "--max-requests", "1000", \
     "--max-requests-jitter", "100", \
     "--timeout", "60", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
