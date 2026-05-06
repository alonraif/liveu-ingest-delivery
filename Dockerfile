FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    lftp \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md /app/
COPY liveu_ingest_delivery /app/liveu_ingest_delivery
RUN pip install .

VOLUME ["/config", "/work", "/storage/liveu/ingest/output"]

ENTRYPOINT ["python", "-m", "liveu_ingest_delivery"]
CMD ["run"]
