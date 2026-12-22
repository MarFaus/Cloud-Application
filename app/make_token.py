"""Выдать токен оператору: python -m app.make_token <имя> (внутри контейнера app)."""
import sys

from app.auth import make_token

print(make_token(sys.argv[1] if len(sys.argv) > 1 else "operator"))
