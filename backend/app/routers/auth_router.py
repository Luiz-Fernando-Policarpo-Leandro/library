from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.database.base import get_db
from app.models.user import User, UserRole
from app.schemas.user import LoginRequest, TokenResponse, UserCreate, UserResponse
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


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.login == payload.login))
    if user is None or not user.ativo or not verify_password(payload.senha, user.senha_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Login ou senha invalidos")
    return TokenResponse(
        access_token=create_access_token(user),
        id_usuario=user.id_usuario,
        nome=user.nome,
        email=user.email,
        login=user.login,
        perfil=user.perfil,
        ativo=user.ativo,
    )
