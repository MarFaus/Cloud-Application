from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth import read_token

router = APIRouter(prefix="/auth", tags=["Auth"])
bearer = HTTPBearer(auto_error=False)


@router.get("/me", summary="Кто я: требуется токен Bearer")
def me(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    username = read_token(credentials.credentials) if credentials else None
    if username is None:
        raise HTTPException(status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    return {"username": username}
