"""Подписанные токены доступа (HMAC-SHA256) на секрете auth_secret. Учётных записей и паролей нет."""
import base64
import hashlib
import hmac
import time

from app.config import settings


def _sign(payload: str) -> str:
    return hmac.new(settings.auth_secret.strip().encode(), payload.encode(), hashlib.sha256).hexdigest()


def make_token(username: str, ttl: int = 900) -> str:
    payload = base64.urlsafe_b64encode(f"{username}|{int(time.time()) + ttl}".encode()).decode()
    return f"{payload}.{_sign(payload)}"


def read_token(token: str) -> str | None:
    """Имя пользователя из действующего токена, иначе None."""
    if not settings.auth_secret:
        return None
    payload, _, signature = token.partition(".")
    if not hmac.compare_digest(signature.encode(), _sign(payload).encode()):
        return None
    username, _, expires = base64.urlsafe_b64decode(payload).decode().rpartition("|")
    return username if int(expires) > time.time() else None
