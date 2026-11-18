from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Cloud Application"
    app_version: str = "0.7"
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

    database_url: str = "sqlite:///./storage/cloud_app.db"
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


settings = Settings()
