from fastapi import APIRouter, Request
from sqlalchemy import text

from app.config import settings
from app.data.database import engine

router = APIRouter(tags=["System"])


@router.get("/status")
def status():
    """Диагностический endpoint для smoke-test и healthcheck. Значения секретов не возвращаются."""
    return {
        "status": "ok",
        "application": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "debug": settings.debug,
        "api_prefix": settings.api_prefix,
        "https_enabled": settings.https_enabled,
        "database": engine.dialect.name,
        "notification_configured": settings.notification_service_url is not None,
        "secrets_loaded": {
            "auth_secret": settings.auth_secret is not None,
            "lab_db_password": settings.lab_db_password is not None,
        },
    }


@router.get("/health", summary="Проверка, что процесс отвечает")
def health():
    """Liveness без обращения к БД: отличает остановленный процесс от недоступной зависимости."""
    return {"status": "ok", "version": settings.app_version}


@router.get("/status/dependencies", summary="Проверка зависимостей: БД и Notification Service")
def dependencies():
    result = {}
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        result["database"] = {"backend": engine.dialect.name, "ok": True}
    except Exception as exc:  # noqa: BLE001 — диагностика должна вернуть причину, а не 500
        result["database"] = {"backend": engine.dialect.name, "ok": False, "error": type(exc).__name__}

    if settings.notification_service_url:
        import httpx
        try:
            r = httpx.get(f"{settings.notification_service_url}/status",
                          timeout=settings.notification_timeout_seconds)
            result["notification"] = {"ok": r.status_code == 200, "http_status": r.status_code}
        except httpx.HTTPError as exc:
            result["notification"] = {"ok": False, "error": type(exc).__name__}
    else:
        result["notification"] = {"ok": False, "error": "not configured"}
    result["status"] = "ok" if all(v["ok"] for v in result.values()) else "degraded"
    return result


@router.get("/connection", summary="Информация о соединении")
def connection_info(request: Request):
    return {
        "scheme": request.url.scheme,
        "host": request.url.hostname,
        "secure": request.url.scheme == "https",
    }
