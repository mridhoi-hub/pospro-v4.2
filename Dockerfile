# Dockerfile produksi POSPro v4 berbasis Python 3.12-slim.
# Jalankan dengan: docker build -t pospro-v4 . && docker run -p 8000:8000 --env-file .env pospro-v4

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Jakarta

WORKDIR /srv/pospro

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts

RUN adduser --disabled-password --gecos "" appuser \
    && chown -R appuser:appuser /srv/pospro

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${APP_PORT:-8000}"]
