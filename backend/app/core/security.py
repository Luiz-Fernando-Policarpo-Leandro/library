
import os
import base64
import hashlib
import hmac
import ipaddress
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
JWT_ISSUER = "entrelinhas-api"
JWT_AUDIENCE = "entrelinhas-web"

ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()
IS_PRODUCTION = ENVIRONMENT == "production"

# Hash válido usado para garantir que o tempo de resposta do login não revele
# se o usuário existe (a verificação bcrypt é executada nos dois casos).
DUMMY_PASSWORD_HASH = "$2b$12$0/AdhIKHUOJg1Sbg6weKIuzDv9CXoLzXuVmT2VIf8.zI5Zakb0bl."


def _environment_bool(name: str, default: str) -> bool:
    value = os.getenv(name, default).strip().lower()
    if not value:
        value = default.strip().lower()
    if value not in {"1", "0", "true", "false", "yes", "no"}:
        raise RuntimeError(f"{name} deve ser um valor booleano.")
    return value in {"1", "true", "yes"}


AUTH_COOKIE_SECURE = _environment_bool(
    "AUTH_COOKIE_SECURE",
    "true" if IS_PRODUCTION else "false",
)
AUTH_COOKIE_SAMESITE = os.getenv("AUTH_COOKIE_SAMESITE", "lax").strip().lower()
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

TRUSTED_PROXY_HEADERS = _environment_bool("TRUSTED_PROXY_HEADERS", "false")

bearer = HTTPBearer(auto_error=False)


def validate_runtime_security_configuration() -> None:
    """Impede a inicialização da API com uma configuração insegura em produção."""
    if not IS_PRODUCTION:
        return

    problems: list[str] = []

    if not AUTH_COOKIE_SECURE:
        problems.append("AUTH_COOKIE_SECURE deve ser true em produção.")
    if len(SECRET_KEY) < 32:
        problems.append("SECRET_KEY deve ter ao menos 32 caracteres.")
    if len(PASSWORD_PEPPER) < 32:
        problems.append("PASSWORD_PEPPER deve ter ao menos 32 caracteres.")
    if SECRET_KEY == PASSWORD_PEPPER:
        problems.append("SECRET_KEY e PASSWORD_PEPPER devem ser diferentes.")
    insecure_origins = [
        origin for origin in AUTH_ALLOWED_ORIGINS if not origin.startswith("https://")
    ]
    if insecure_origins:
        problems.append(
            "AUTH_ALLOWED_ORIGINS deve usar https em produção: "
            + ", ".join(insecure_origins)
        )

    if problems:
        raise RuntimeError(
            "Configuração insegura para o ambiente de produção:\n- "
            + "\n- ".join(problems)
        )


validate_runtime_security_configuration()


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


def verify_password(password: str, password_hash: str | None) -> bool:
    """Compara a senha com o hash no formato atual (pepper + bcrypt)."""
    prepared_password = _prepare_password(password)

    if not password_hash:
        bcrypt.checkpw(prepared_password, DUMMY_PASSWORD_HASH.encode())
        return False

    try:
        return bcrypt.checkpw(
            prepared_password,
            password_hash.encode(),
        )
    except (ValueError, TypeError):
        bcrypt.checkpw(prepared_password, DUMMY_PASSWORD_HASH.encode())
        return False


def verify_legacy_password(password: str, password_hash: str | None) -> bool:
    """Compara a senha com hashes no formato antigo (bcrypt sem pepper).

    Somente hashes já existentes no banco são aceitos nesse formato. No primeiro
    login bem-sucedido o hash é regravado no formato atual.
    """
    raw_password = password.encode("utf-8")[:72]

    if not password_hash:
        bcrypt.checkpw(raw_password, DUMMY_PASSWORD_HASH.encode())
        return False

    try:
        return bcrypt.checkpw(
            raw_password,
            password_hash.encode(),
        )
    except (ValueError, TypeError):
        bcrypt.checkpw(raw_password, DUMMY_PASSWORD_HASH.encode())
        return False


def create_access_token(user: User) -> str:
    expire = datetime.now(timezone.utc) + ACCESS_TOKEN_LIFETIME

    payload = {
        "sub": str(user.id_usuario),
        "perfil": user.perfil.value,
        "ver": user.credencial_versao,
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "jti": base64.urlsafe_b64encode(os.urandom(16)).decode().rstrip("="),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_client_ip(request: Request) -> str:
    """Resolve o IP do cliente, considerando proxies apenas quando confiáveis."""
    if TRUSTED_PROXY_HEADERS:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            candidate = forwarded_for.split(",")[0].strip()
            try:
                ipaddress.ip_address(candidate)
            except ValueError:
                pass
            else:
                return candidate

    client = request.client
    return client.host if client else "unknown"


def validate_request_origin(
    request: Request,
    *,
    allow_missing: bool = False,
) -> None:
    """Bloqueia requisições originadas de sites não permitidos.

    ``allow_missing`` permite requisições sem o cabeçalho ``Origin`` (clientes
    que não são navegadores), mas continua rejeitando navegação cross-site
    identificada pelo cabeçalho ``Sec-Fetch-Site``.
    """
    origin = request.headers.get("origin")
    if origin is None:
        if allow_missing:
            if request.headers.get("sec-fetch-site", "").strip().lower() == "cross-site":
                raise HTTPException(
                    status.HTTP_403_FORBIDDEN,
                    "Origem da requisicao nao permitida",
                )
            return
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Origem da requisicao nao permitida",
        )

    if origin not in AUTH_ALLOWED_ORIGINS:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Origem da requisicao nao permitida",
        )


def validate_cookie_request_origin(request: Request) -> None:
    """Protege operações que alteram estado executadas com o cookie de sessão."""
    if request.method.upper() in {"GET", "HEAD", "OPTIONS"}:
        return
    validate_request_origin(request)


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
            audience=JWT_AUDIENCE,
            issuer=JWT_ISSUER,
            options={
                "require": ["exp", "sub", "iss", "aud", "ver"],
                "verify_aud": True,
                "verify_iss": True,
            },
        )
        user_id = int(payload["sub"])
        token_version = int(payload["ver"])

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

    if user.credencial_versao != token_version:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Sessao expirada. Entre novamente.",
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
