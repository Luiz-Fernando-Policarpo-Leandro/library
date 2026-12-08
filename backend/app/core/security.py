
import os
import base64
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.base import get_db
from app.models.user import User


SECRET_KEY = os.getenv("SECRET_KEY")
PASSWORD_PEPPER = os.getenv("PASSWORD_PEPPER")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY não configurado.")

if not PASSWORD_PEPPER:
    raise RuntimeError("PASSWORD_PEPPER não configurado.")

ALGORITHM = "HS256"
ACCESS_TOKEN_COOKIE = "access_token"
ACCESS_TOKEN_LIFETIME = timedelta(hours=8)


def _environment_bool(name: str, default: str) -> bool:
    value = os.getenv(name, default).lower()
    if value not in {"1", "0", "true", "false", "yes", "no"}:
        raise RuntimeError(f"{name} deve ser um valor booleano.")
    return value in {"1", "true", "yes"}


AUTH_COOKIE_SECURE = _environment_bool(
    "AUTH_COOKIE_SECURE",
    "true" if os.getenv("ENVIRONMENT", "").lower() == "production" else "false",
)
AUTH_COOKIE_SAMESITE = os.getenv("AUTH_COOKIE_SAMESITE", "lax").lower()
if AUTH_COOKIE_SAMESITE not in {"lax", "strict", "none"}:
    raise RuntimeError("AUTH_COOKIE_SAMESITE deve ser lax, strict ou none.")
if AUTH_COOKIE_SAMESITE == "none" and not AUTH_COOKIE_SECURE:
    raise RuntimeError("Cookies SameSite=None exigem AUTH_COOKIE_SECURE=true.")
AUTH_ALLOWED_ORIGINS = tuple(
    origin.strip()
    for origin in os.getenv("AUTH_ALLOWED_ORIGINS", "http://localhost:4200").split(",")
    if origin.strip()
)
if not AUTH_ALLOWED_ORIGINS or any("*" in origin for origin in AUTH_ALLOWED_ORIGINS):
    raise RuntimeError("AUTH_ALLOWED_ORIGINS deve conter origens explícitas.")
bearer = HTTPBearer(auto_error=False)


def _prepare_password(password: str) -> bytes:
    digest = hmac.new(
        PASSWORD_PEPPER.encode("utf-8"),
        password.encode("utf-8"),
        hashlib.sha384,
    ).digest()

    return base64.b64encode(digest)


def hash_password(password: str) -> str:
    prepared_password = _prepare_password(password)

    return bcrypt.hashpw(
        prepared_password,
        bcrypt.gensalt(rounds=12),
    ).decode()


def verify_password(password: str, password_hash: str) -> bool:
    prepared_password = _prepare_password(password)

    return bcrypt.checkpw(
        prepared_password,
        password_hash.encode(),
    )


def create_access_token(user: User) -> str:
    expire = datetime.now(timezone.utc) + ACCESS_TOKEN_LIFETIME

    payload = {
        "sub": str(user.id_usuario),
        "perfil": user.perfil.value,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def validate_cookie_request_origin(request: Request) -> None:
    if request.method.upper() in {"GET", "HEAD", "OPTIONS"}:
        return
    origin = request.headers.get("origin")
    if origin not in AUTH_ALLOWED_ORIGINS:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Origem da requisicao nao permitida",
        )


def get_optional_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User | None:
    token = credentials.credentials if credentials else request.cookies.get(ACCESS_TOKEN_COOKIE)
    if token is None:
        return None
    if credentials is None:
        validate_cookie_request_origin(request)

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        user_id = int(payload["sub"])

    except (jwt.PyJWTError, KeyError, ValueError, TypeError):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Token invalido",
        )

    user = db.scalar(select(User).where(User.id_usuario == user_id))
    if user is None or not user.ativo:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Usuario inativo ou inexistente",
        )

    return user


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    user = get_optional_current_user(request, credentials, db)
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Autenticacao necessaria",
        )
    return user
