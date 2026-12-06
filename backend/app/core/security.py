
import os
import base64
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from fastapi import Depends, HTTPException, status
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
    expire = datetime.now(timezone.utc) + timedelta(hours=8)

    payload = {
        "sub": str(user.id_usuario),
        "perfil": user.perfil.value,
        "exp": expire,
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Autenticacao necessaria",
        )

    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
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
