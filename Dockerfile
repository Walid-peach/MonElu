FROM python:3.11.18-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt

RUN useradd --system --uid 10001 --no-create-home --home-dir /app monelu

COPY data/geo/ data/geo/
COPY data/migrations/ data/migrations/
COPY scripts/migrate.py scripts/migrate.py
COPY rag/ rag/
COPY api/ api/

USER monelu

ENV PORT=8000
EXPOSE 8000

CMD ["/bin/sh", "-c", "python scripts/migrate.py && exec uvicorn api.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'"]
