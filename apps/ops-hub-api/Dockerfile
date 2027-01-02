# ops-hub-api — hardened image: python:3.12-slim, non-root `app`, read-only-rootfs friendly.
#   docker build -t smithaalbaek-ops-hub-api .                 (runtime, default/last stage)
#   docker build --target test -t smithaalbaek-ops-hub-api:test . && docker run --rm smithaalbaek-ops-hub-api:test

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    FASTEMBED_CACHE_PATH=/opt/fastembed_cache \
    EMBEDDING_PROVIDER=onnx

WORKDIR /app

RUN groupadd --system app && useradd --system --gid app --home /app --shell /usr/sbin/nologin app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini pyproject.toml ./
COPY alembic ./alembic
COPY app ./app
COPY evals ./evals

# Bake the quantized multilingual CPU ONNX embedding model at build time so hardened
# read_only: true production containers perform zero runtime downloads and zero writes outside /tmp.
RUN mkdir -p /opt/fastembed_cache \
    && python -c "from app.embeddings import prefetch_onnx_model; prefetch_onnx_model('/opt/fastembed_cache')" \
    && chown -R root:root /opt/fastembed_cache \
    && chmod -R a+rX /opt/fastembed_cache

ENV HF_HUB_OFFLINE=1

# ---------------------------------------------------------------------------------------------
FROM base AS test
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests ./tests
RUN chown -R app:app /app
USER app
CMD ["python", "-m", "pytest", "-v", "-p", "no:cacheprovider"]

# ---------------------------------------------------------------------------------------------
FROM base AS runtime
# Pre-compile bytecode at build time: the container runs with a read-only root filesystem.
RUN python -m compileall -q app alembic evals && chown -R root:root /app && chmod -R a+rX /app
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; r = urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3); assert r.status == 200"

# Single worker on purpose: Prometheus counters stay coherent without a shared multiprocess dir.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips=172.16.0.0/12", "--no-access-log", "--timeout-graceful-shutdown", "10"]
