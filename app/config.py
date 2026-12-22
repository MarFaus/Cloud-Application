from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Cloud Application"
    app_version: str = "0.8.1"
    app_description: str = (
        "Учебное серверное приложение для изучения "
        "разработки программного обеспечения облачных систем."
    )
    app_env: Literal["development", "testing", "production"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    debug: bool = False
    log_level: str = "INFO"

    api_prefix: str = "/api"

    # HTTPS / TLS (ветка feature/https)
    https_enabled: bool = False
    https_port: int = 8443
    ssl_certfile: str | None = None
    ssl_keyfile: str | None = None

    # База данных: если задан DB_HOST — PostgreSQL (пароль из secrets/lab_db_password),
    # иначе SQLite по DATABASE_URL.
    database_url: str = "sqlite:///./storage/cloud_app.db"
    db_host: str | None = None
    db_port: int = 5432
    db_name: str = "cloud_application"
    db_user: str = "postgres"

    # Notification Service (внутренний сервис Compose)
    notification_service_url: str | None = None
    notification_timeout_seconds: float = 2.0
    storage_path: str = "storage/objects"
    max_upload_size: int = 5 * 1024 * 1024  # 5 МБ

    # Секреты читаются из файлов каталога secrets/ (имя файла = имя поля).
    # В контейнере каталог подключается как /app/secrets (read-only bind mount).
    auth_secret: str | None = None
    lab_db_password: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        secrets_dir="secrets",
    )

    @property
    def sqlalchemy_url(self) -> str:
        if not self.db_host:
            return self.database_url
        from sqlalchemy.engine import URL
        return URL.create(
            "postgresql+psycopg2",
            username=self.db_user,
            password=(self.lab_db_password or "").strip(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        ).render_as_string(hide_password=False)


settings = Settings()
