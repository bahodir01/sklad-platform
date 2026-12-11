# Group Notifier — автономный сервис рассылки в Telegram-группы.
# Отдельный образ: не содержит кода backend/app, не знает о PostgreSQL/Redis.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    NOTIFIER_DATA_FILE=/data/notifier.json

WORKDIR /srv

COPY pyproject.toml ./
COPY notifier ./notifier
RUN pip install .

RUN useradd --create-home --uid 1000 appuser && mkdir -p /data && chown appuser:appuser /data
USER appuser
VOLUME ["/data"]

EXPOSE 8090
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8090/health')" || exit 1

CMD ["uvicorn", "notifier.main:app", "--host", "0.0.0.0", "--port", "8090"]
