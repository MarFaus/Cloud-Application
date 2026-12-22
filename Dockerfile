FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt ./
RUN python -m pip install \
    --no-cache-dir \
    -r requirements.txt

RUN useradd \
    --create-home \
    --shell /usr/sbin/nologin \
    appuser

COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser migrations ./migrations
COPY --chown=appuser:appuser alembic.ini ./
COPY --chown=appuser:appuser run.py ./

# Каталог для SQLite и загружаемых объектов: appuser должен иметь право записи
RUN install -d -o appuser -g appuser /app/storage /app/storage/objects

USER appuser

EXPOSE 8000

LABEL org.opencontainers.image.title="Cloud Application"
LABEL org.opencontainers.image.version="0.9.0"

CMD ["python", "run.py"]
