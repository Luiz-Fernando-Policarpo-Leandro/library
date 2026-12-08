from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import (
    ACCESS_TOKEN_COOKIE,
    ACCESS_TOKEN_LIFETIME,
    AUTH_COOKIE_SAMESITE,
    AUTH_COOKIE_SECURE,
    AUTH_ALLOWED_ORIGINS,
    create_access_token,
    get_current_user,
    validate_cookie_request_origin,
    verify_password,
)
from app.database.base import get_db
from app.models.user import User, UserRole
from app.schemas.user import LoginRequest, UserCreate, UserResponse
from app.services.user_service import DuplicateUserError, create_user

router = APIRouter(prefix="/api", tags=["Autenticacao"])


@router.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_reader(payload: UserCreate, db: Session = Depends(get_db)):
    try:
        return create_user(
            db,
            name=payload.nome,
            email=str(payload.email),
            login=payload.login,
            password=payload.senha,
            role=UserRole.READER,
        )
    except DuplicateUserError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Login ou e-mail ja cadastrado")


@router.post("/auth/login", response_model=UserResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    origin = request.headers.get("origin")
    if origin is not None and origin not in AUTH_ALLOWED_ORIGINS:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Origem da requisicao nao permitida")
    user = db.scalar(select(User).where(User.login == payload.login))
    if user is None or not user.ativo or not verify_password(payload.senha, user.senha_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Login ou senha invalidos")
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE,
        value=create_access_token(user),
        max_age=int(ACCESS_TOKEN_LIFETIME.total_seconds()),
        httponly=True,
        secure=AUTH_COOKIE_SECURE,
        samesite=AUTH_COOKIE_SAMESITE,
        path="/api",
    )
    return user


@router.get("/auth/me", response_model=UserResponse)
def current_user(current: User = Depends(get_current_user)):
    return current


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
