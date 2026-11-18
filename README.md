# Cloud Application

Учебное серверное приложение по модулю **ПМ.03 «Разработка программного обеспечения облачных систем»**.
Это REST API на FastAPI с хранилищем файловых объектов. Настройки задаются через переменные окружения, секреты читаются из файлов. Приложение разворачивается в Docker-контейнере.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Version](https://img.shields.io/badge/version-0.7-blue)

## Возможности

| Область | Что есть |
|---|---|
| API | FastAPI, Swagger UI на `/docs` (с корня `/` идёт редирект на `/docs`) |
| Хранилище | загрузка, просмотр, скачивание и удаление файлов (`/objects`); метаданные хранятся в SQLite, файлы в `storage/objects` |
| БД | SQLAlchemy 2 и миграции Alembic |
| Конфигурация | Pydantic Settings: переменные окружения и `.env` |
| Секреты | отдельные файлы в каталоге `secrets/`; в контейнере подключаются как read-only mount |
| HTTPS | необязательный запуск Uvicorn с TLS-сертификатом |
| Контейнер | образ на `python:3.12-slim`, приложение работает от непривилегированного пользователя `appuser` |

## API

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/status` | состояние приложения: версия и окружение; показывает только факт наличия секретов, без их значений |
| GET | `/connection` | схема и хост текущего соединения (HTTP или HTTPS) |
| GET | `/services/` | список облачных сервисов |
| POST | `/objects` | загрузить файл (multipart, до 5 МБ) |
| GET | `/objects` | список объектов |
| GET | `/objects/{id}` | сведения об объекте |
| GET | `/objects/{id}/download` | скачать файл |
| DELETE | `/objects/{id}` | удалить объект |

## Быстрый старт (локально)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # при необходимости отредактировать
python run.py
```

После запуска откройте http://127.0.0.1:8000/docs.

## Запуск в Docker

Сборка образа. В метку записывается Git-ревизия, из которой собран образ:

```bash
sudo docker build \
    --label "org.opencontainers.image.revision=$(git rev-parse HEAD)" \
    -t cloud-application:0.7 .
```

Подготовка конфигурации и секретов. Пример конфигурации лежит в `.env.example`; в каждом файле секрета хранится только его значение. Права выданы UID/GID 1000, это `appuser` внутри образа:

```bash
sudo install -d -m 0750 /etc/cloud-application-container/secrets
echo -n '<значение>' | sudo tee /etc/cloud-application-container/secrets/auth_secret >/dev/null
echo -n '<значение>' | sudo tee /etc/cloud-application-container/secrets/lab_db_password >/dev/null
sudo chown -R 1000:1000 /etc/cloud-application-container/secrets
sudo chmod 0640 /etc/cloud-application-container/secrets/*
```

Запуск контейнера:

```bash
sudo docker run -d \
    --name cloud-application \
    --restart unless-stopped \
    --env-file /etc/cloud-application-container/app.env \
    -e APP_HOST=0.0.0.0 -e APP_PORT=8000 \
    -v /etc/cloud-application-container/secrets:/app/secrets:ro \
    -p 127.0.0.1:8080:8000 \
    cloud-application:0.7

curl http://127.0.0.1:8080/status
```

Откат на предыдущую версию: остановить и удалить контейнер, затем снова выполнить `docker run` с прежним тегом образа.

## Конфигурация

| Переменная | По умолчанию | Описание |
|---|---|---|
| `APP_ENV` | `development` | `development` / `testing` / `production` |
| `APP_HOST`, `APP_PORT` | `127.0.0.1`, `8000` | адрес прослушивания |
| `DEBUG` | `false` | режим отладки |
| `LOG_LEVEL` | `INFO` | уровень логирования |
| `DATABASE_URL` | `sqlite:///./storage/cloud_app.db` | строка подключения к БД |
| `STORAGE_PATH` | `storage/objects` | каталог файлов |
| `MAX_UPLOAD_SIZE` | `5242880` | лимит размера загрузки, байт |
| `HTTPS_ENABLED` | `false` | запуск с TLS |
| `SSL_CERTFILE`, `SSL_KEYFILE` | — | пути к сертификату и ключу |

Секреты `auth_secret` и `lab_db_password` читаются из файлов `secrets/<имя>` и в ответах API не выводятся. Файлы `.env` и каталог `secrets/` исключены из Git.

## Структура

```
app/
  config.py        настройки (Pydantic Settings)
  main.py          создание FastAPI-приложения
  routers/         маршруты: system, services, objects
  schemas/         Pydantic-схемы
  services/        бизнес-логика
  data/            SQLAlchemy: подключение и модели
migrations/        миграции Alembic
Dockerfile         образ приложения
run.py             точка входа (Uvicorn, HTTP/HTTPS)
```

## Версия 0.7

- Подготовлен контейнерный deployment: Dockerfile, `.dockerignore`, read-only mount для секретов.
- Добавлена поддержка HTTPS и endpoint `/connection`.
- `/status` возвращает версию и окружение и показывает, загружены ли секреты; сами значения не выводятся.
- Исправлено: каталог `storage` в образе создавался от root, из-за чего SQLite не мог открыть файл базы.

Ещё не сделано: драйвер PostgreSQL, аутентификация, структурированные JSON-логи.
