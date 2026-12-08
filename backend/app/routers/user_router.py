from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.base import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserResponse
from app.services.user_service import DuplicateUserError, create_user

router = APIRouter(prefix="/api/backoffice/escritores", tags=["BackOffice"])
users_router = APIRouter(prefix="/api/backoffice/usuarios", tags=["BackOffice"])


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_writer(payload: UserCreate, db: Session = Depends(get_db),
                  current: User = Depends(get_current_user)):
    if current.perfil != UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito ao BackOffice")
    try:
        return create_user(
            db,
            name=payload.nome,
            email=str(payload.email),
            login=payload.login,
            password=payload.senha,
            role=UserRole.WRITER,
        )
    except DuplicateUserError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Login ou e-mail ja cadastrado")


@users_router.get("", response_model=list[UserResponse])
def list_users(
    perfil: UserRole | None = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if current.perfil != UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito ao BackOffice")
    query = select(User).order_by(User.nome, User.id_usuario)
    if perfil is not None:
        query = query.where(User.perfil == perfil)
    return db.scalars(query).all()


@users_router.post("/{user_id}/promover", response_model=UserResponse)
def promote_reader(
    user_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if current.perfil != UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito ao BackOffice")
    user = db.scalar(select(User).where(User.id_usuario == user_id))
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")
    if user.perfil != UserRole.READER or not user.ativo:
        raise HTTPException(status.HTTP_409_CONFLICT, "Somente leitores ativos podem ser promovidos")
    user.perfil = UserRole.WRITER
    db.commit()
    db.refresh(user)
    return user