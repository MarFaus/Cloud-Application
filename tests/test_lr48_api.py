"""ЛР 48. Автоматизированные проверки HTTP API Cloud Application (TC-001, TC-002, TC-003, TC-008).

Тесты идут на учебный стенд по HTTPS через Nginx и ничего не создают и не удаляют.

Переменные окружения:
  CLOUDAPP_URL      адрес приложения, например https://cloudapp.test
  CLOUDAPP_CA       путь к сертификату учебного CA
  CLOUDAPP_RESOLVE  (необязательно) IP сервера для имени из CLOUDAPP_URL. Аналог curl --resolve:
                    нужен, когда имя не прописано в hosts. Сертификат при этом всё равно
                    проверяется по имени из CLOUDAPP_URL.
"""
import os
import ssl

import httpx
import pytest


class ResolveTransport(httpx.HTTPTransport):
    """Отправляет запрос на заданный IP, оставляя имя хоста в заголовке Host и в TLS (SNI)."""

    def __init__(self, ip: str, **kwargs):
        super().__init__(**kwargs)
        self.ip = ip

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        original_url = request.url
        request.headers["Host"] = original_url.host
        request.extensions["sni_hostname"] = original_url.host
        request.url = original_url.copy_with(host=self.ip)
        try:
            return super().handle_request(request)
        finally:
            # в response.url и в выводе pytest остаётся исходное имя
            request.url = original_url


@pytest.fixture
def client():
    url = os.environ["CLOUDAPP_URL"]
    ca = os.environ["CLOUDAPP_CA"]
    assert url.startswith("https://")
    context = ssl.create_default_context(cafile=ca)
    ip = os.environ.get("CLOUDAPP_RESOLVE")
    transport = ResolveTransport(ip, verify=context) if ip else None
    with httpx.Client(base_url=url, verify=context, transport=transport,
                      timeout=10, trust_env=False,
                      follow_redirects=False) as c:
        yield c


def test_tc001_status(client):
    response = client.get("/status")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_tc002_https(client):
    response = client.get("/status")
    assert response.url.scheme == "https"
    assert response.status_code == 200


def test_tc003_docs(client):
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "swagger-ui" in response.text.lower()


def test_tc003_openapi(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "openapi" in schema
    assert "/status" in schema["paths"]


def test_tc008_unauthenticated(client):
    response = client.get("/auth/me")
    body = response.json()
    # ЛР 51: при отказе в ответе не должно быть сведений профиля
    protected = {"id", "username", "email", "roles", "permissions", "is_active"}
    assert not protected & set(body if isinstance(body, dict) else {})
    assert response.status_code == 401
    assert "detail" in body
