import secrets
from datetime import datetime, timedelta, timezone

from app.core.config import settings


_TOKEN_TTL_MIN = 24 * 60
_tokens: dict[str, datetime] = {}


def login(username: str, password: str) -> str | None:
    if username != settings.admin_username or password != settings.admin_password:
        return None
    token = secrets.token_urlsafe(24)
    _tokens[token] = datetime.now(timezone.utc) + timedelta(minutes=_TOKEN_TTL_MIN)
    return token


def validate_token(token: str) -> bool:
    exp = _tokens.get(token)
    if not exp:
        return False
    if exp < datetime.now(timezone.utc):
        _tokens.pop(token, None)
        return False
    return True
