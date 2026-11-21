FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv
RUN python -m pip install --no-cache-dir "fastapi>=0.100" "uvicorn>=0.20" \
    && useradd --create-home --shell /usr/sbin/nologin notifier
COPY --chown=notifier:notifier main.py ./
USER notifier
EXPOSE 9000

LABEL org.opencontainers.image.title="Cloud Application Notification Service"
LABEL org.opencontainers.image.version="0.8"

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9000"]
