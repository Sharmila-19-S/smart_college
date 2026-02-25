from fastapi import APIRouter, HTTPException

from app.schemas.auth import LoginIn, LoginOut
from app.services.auth import login

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginOut)
def login_api(payload: LoginIn):
    token = login(payload.username, payload.password)
    if not token:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return LoginOut(access_token=token)
