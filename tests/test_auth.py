"""Проверки токенов без сети: python -m pytest tests/test_auth.py"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.auth import make_token
from app.config import settings
from app.routers import auth

settings.auth_secret = "test-only-secret"
app = FastAPI()
app.include_router(auth.router)
client = TestClient(app)


def me(token=None):
    return client.get("/auth/me", headers={"Authorization": f"Bearer {token}"} if token else {})


def test_no_token():
    assert me().status_code == 401


def test_valid_token():
    assert me(make_token("operator")).json() == {"username": "operator"}


def test_bad_signature_and_expired():
    assert me(make_token("operator") + "0").status_code == 401
    assert me("abc.def").status_code == 401
    assert me(make_token("operator", ttl=-1)).status_code == 401
