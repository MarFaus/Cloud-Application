from fastapi import APIRouter, Request
from app.config import settings

router = APIRouter(tags=["System"])


@router.get("/status")
def status():
    """Диагностический endpoint для smoke-test. Значения секретов не возвращаются."""
    return {
        "status": "ok",
        "application": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "debug": settings.debug,
        "api_prefix": settings.api_prefix,
        "https_enabled": settings.https_enabled,
        "secrets_loaded": {
            "auth_secret": settings.auth_secret is not None,
            "lab_db_password": settings.lab_db_password is not None,
        },
    }


@router.get("/connection", summary="Информация о соединении")
def connection_info(request: Request):
    return {
        "scheme": request.url.scheme,
        "host": request.url.hostname,
        "secure": request.url.scheme == "https",
    }
