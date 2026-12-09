from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.rate_limit import LOGIN_ACCOUNT_LIMIT, LOGIN_IP_LIMIT, REGISTER_LIMIT
from app.core.security import (
    ACCESS_TOKEN_COOKIE,
    ACCESS_TOKEN_LIFETIME,
    AUTH_COOKIE_SAMESITE,
    AUTH_COOKIE_SECURE,
    create_access_token,
    get_client_ip,
    get_current_user,
    hash_password,
    validate_cookie_request_origin,
    validate_request_origin,
    verify_legacy_password,
    verify_password,
)
from app.database.base import get_db
from app.models.user import User, UserRole
from app.schemas.user import LoginRequest, PasswordChangeRequest, UserCreate, UserResponse
from app.services.user_service import DuplicateUserError, create_user

router = APIRouter(prefix="/api", tags=["Autenticacao"])

_NO_STORE_HEADERS = {"Cache-Control": "no-store", "Pragma": "no-cache"}


def _set_auth_cookie(response: Response, user: User) -> None:
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE,
        value=create_access_token(user),
        max_age=int(ACCESS_TOKEN_LIFETIME.total_seconds()),
        httponly=True,
        secure=AUTH_COOKIE_SECURE,
        samesite=AUTH_COOKIE_SAMESITE,
        path="/api",
    )


@router.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_reader(payload: UserCreate, request: Request, response: Response,
                    db: Session = Depends(get_db)):
    validate_request_origin(request, allow_missing=True)

    client_ip = get_client_ip(request)
    retry_after = REGISTER_LIMIT.hit(f"register:{client_ip}")
    if retry_after:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Limite de cadastros atingido. Tente novamente mais tarde.",
            headers={"Retry-After": str(retry_after)},
        )

    try:
        user = create_user(
            db,
            name=payload.nome,
            email=str(payload.email),
            login=payload.login,
            password=payload.senha,
            role=UserRole.READER,
        )
    except DuplicateUserError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Login ou e-mail ja cadastrado")

    for header, value in _NO_STORE_HEADERS.items():
        response.headers[header] = value
    return user


@router.post("/auth/login", response_model=UserResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    validate_request_origin(request, allow_missing=True)

    client_ip = get_client_ip(request)
    account_key = f"login:conta:{payload.login.strip().lower()}"
    ip_key = f"login:ip:{client_ip}"

    retry_after = LOGIN_ACCOUNT_LIMIT.hit(account_key)
    if retry_after == 0:
        retry_after = LOGIN_IP_LIMIT.hit(ip_key)

    if retry_after:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Muitas tentativas de login. Aguarde alguns minutos e tente novamente.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.scalar(select(User).where(User.login == payload.login))
    authenticated = False
    needs_rehash = False

    if user is None or not user.ativo:
        # Mantém o custo computacional equivalente ao de um usuário existente,
        # evitando revelar quais logins existem (timing).
        verify_password(payload.senha, None)
        verify_legacy_password(payload.senha, None)
    else:
        if verify_password(payload.senha, user.senha_hash):
            authenticated = True
        elif verify_legacy_password(payload.senha, user.senha_hash):
            authenticated = True
            needs_rehash = True

    if not authenticated:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Login ou senha invalidos")

    if needs_rehash and user is not None:
        user.senha_hash = hash_password(payload.senha)
        db.commit()
        db.refresh(user)

    LOGIN_ACCOUNT_LIMIT.reset(account_key)
    LOGIN_IP_LIMIT.release(ip_key)

    _set_auth_cookie(response, user)
    for header, value in _NO_STORE_HEADERS.items():
        response.headers[header] = value
    return user


@router.get("/auth/me", response_model=UserResponse)
def current_user(response: Response, current: User = Depends(get_current_user)):
    for header, value in _NO_STORE_HEADERS.items():
        response.headers[header] = value
    return current


@router.patch("/auth/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if not verify_password(payload.senha_atual, current.senha_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Senha atual invalida")
    if verify_password(payload.nova_senha, current.senha_hash):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "A nova senha deve ser diferente da senha atual",
        )

    current.senha_hash = hash_password(payload.nova_senha)
    current.credencial_versao += 1
    db.commit()
    db.refresh(current)

    _set_auth_cookie(response, current)
    for header, value in _NO_STORE_HEADERS.items():
        response.headers[header] = value
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response):
    if request.cookies.get(ACCESS_TOKEN_COOKIE):
        validate_cookie_request_origin(request)
    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE,
        path="/api",
        httponly=True,
        secure=AUTH_COOKIE_SECURE,
        samesite=AUTH_COOKIE_SAMESITE,
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
