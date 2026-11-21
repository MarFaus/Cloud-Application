"""Notification Service — внутренний сервис Cloud Application (порт 9000, наружу не публикуется)."""
from datetime import datetime, timezone

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Notification Service", version="0.8")
_sent: list[dict] = []


class Notification(BaseModel):
    recipient: str
    message: str


@app.get("/status")
def status():
    return {"status": "ok", "service": "notification", "version": "0.8", "sent": len(_sent)}


@app.post("/notify", status_code=202)
def notify(n: Notification):
    item = {"id": len(_sent) + 1, "recipient": n.recipient, "message": n.message,
            "accepted_at": datetime.now(timezone.utc).isoformat()}
    _sent.append(item)
    return item
