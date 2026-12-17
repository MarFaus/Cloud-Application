"""ЛР 48, самостоятельные задания (СРСП № 32).

1. TC-006 и TC-007 на отдельном тестовом окружении: приложение поднимается в процессе pytest
   (FastAPI TestClient) с временной SQLite-базой и временным каталогом файлов. Рабочая база
   PostgreSQL стенда не используется.
2. Та же проверка TC-001, что и в test_lr48_api.py, но через TestClient, без сети, TLS и Nginx.

Для сравнения TC-006 и TC-007 выполняются и по HTTPS на стенде: оба запроса только читают
(404 и отказ валидации 422 до записи в базу), число объектов сверяется до и после.
"""
import importlib
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests.test_lr48_api import client  # noqa: E402,F401  (fixture HTTPS-клиента)

MISSING_ID = 999999


@pytest.fixture(scope="module")
def local_client(tmp_path_factory, monkeypatch_module):
    """Изолированное приложение: SQLite и файлы во временном каталоге, без DB_HOST."""
    tmp = tmp_path_factory.mktemp("cloudapp_lr48")
    monkeypatch_module.setenv("DB_HOST", "")
    monkeypatch_module.setenv("DATABASE_URL", f"sqlite:///{(tmp / 'test.db').as_posix()}")
    monkeypatch_module.setenv("STORAGE_PATH", str(tmp / "objects"))
    monkeypatch_module.setenv("APP_ENV", "testing")
    monkeypatch_module.delenv("NOTIFICATION_SERVICE_URL", raising=False)
    for name in [m for m in sys.modules if m == "app" or m.startswith("app.")]:
        del sys.modules[name]
    main = importlib.import_module("app.main")
    from app.data.database import engine
    assert engine.url.get_backend_name() == "sqlite", "тест не должен ходить в PostgreSQL"
    assert str(tmp) in str(engine.url.database).replace("/", os.sep)
    with TestClient(main.app) as c:
        yield c
    engine.dispose()


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


# --- Самостоятельное задание 1: изолированное окружение -------------------------------

def test_tc006_missing_object_local(local_client):
    assert local_client.get("/objects").json() == []
    response = local_client.get(f"/objects/{MISSING_ID}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Object not found"}


def test_tc007_missing_file_local(local_client):
    before = len(local_client.get("/objects").json())
    response = local_client.post("/objects")
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(e["loc"] == ["body", "file"] and e["type"] == "missing" for e in errors)
    assert len(local_client.get("/objects").json()) == before


# --- Самостоятельное задание 2: TC-001 через TestClient --------------------------------

def test_tc001_status_testclient(local_client):
    response = local_client.get("/status")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "sqlite"


# --- Те же TC-006 и TC-007 по HTTPS на стенде (только чтение) --------------------------

def test_tc006_missing_object_https(client):
    response = client.get(f"/objects/{MISSING_ID}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Object not found"}


def test_tc007_missing_file_https(client):
    before = len(client.get("/objects").json())
    response = client.post("/objects")
    assert response.status_code == 422
    assert any(e["loc"] == ["body", "file"] for e in response.json()["detail"])
    assert len(client.get("/objects").json()) == before


# --- ЛР 51, СРСП № 35: SEC-07 (только изолированное окружение) --------------------------

@pytest.mark.xfail(strict=True, reason="DEF-003: в 0.8 Objects API не требует аутентификации")
def test_sec07_delete_requires_auth_local(local_client):
    created = local_client.post("/objects", files={"file": ("sec07.txt", b"LR51 SEC-07\n", "text/plain")})
    assert created.status_code == 201
    object_id = created.json()["id"]
    try:
        response = local_client.delete(f"/objects/{object_id}")   # без заголовка Authorization
        assert response.status_code == 401
    finally:
        local_client.delete(f"/objects/{object_id}")              # уборка, если тест упал раньше
