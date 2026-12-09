from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import get_current_user, get_optional_current_user, hash_password
from app.database.base import get_db
from app.models.book import Book
from app.models.user import User, UserRole
from app.schemas.book import BookResponse
from app.schemas.user import (
    PasswordResetRequest,
    UserCreate,
    UserProfileResponse,
    UserResponse,
    UserSituationRequest,
)
from app.routers.book_router import serialize_book
from app.services.user_service import DuplicateUserError, create_user

router = APIRouter(prefix="/api/backoffice/escritores", tags=["BackOffice"])
users_router = APIRouter(prefix="/api/backoffice/usuarios", tags=["BackOffice"])
profile_router = APIRouter(prefix="/api/users", tags=["Usuários"])


def can_view_private_profile(user_id: int, current: User | None) -> bool:
    return current is not None and (
        current.perfil == UserRole.BACKOFFICE or current.id_usuario == user_id
    )


def can_view_profile(user: User, current: User | None) -> bool:
    return user.perfil != UserRole.BACKOFFICE or (
        current is not None and current.perfil == UserRole.BACKOFFICE
    )


def can_view_inactive_profile(current: User | None) -> bool:
    return current is not None and current.perfil == UserRole.BACKOFFICE


@profile_router.get(
    "/{user_id}",
    response_model=UserProfileResponse,
    response_model_exclude_none=True,
)
def get_profile(
    user_id: int,
    db: Session = Depends(get_db),
    current: User | None = Depends(get_optional_current_user),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")

    if not can_view_profile(user, current):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")

    can_view_private = can_view_private_profile(user_id, current)
    if not user.ativo and not can_view_inactive_profile(current):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")

    return UserProfileResponse(
        id_usuario=user.id_usuario,
        nome=user.nome,
        email=user.email if can_view_private else None,
        login=user.login if can_view_private else None,
        perfil=user.perfil,
        ativo=user.ativo if can_view_private else None,
    )


@profile_router.get("/{user_id}/books", response_model=list[BookResponse])
def list_profile_books(
    user_id: int,
    db: Session = Depends(get_db),
    current: User | None = Depends(get_optional_current_user),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")

    if not can_view_profile(user, current):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")

    can_view_private = can_view_private_profile(user_id, current)
    if not user.ativo and not can_view_inactive_profile(current):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")

    query = (
        select(Book)
        .options(selectinload(Book.autor), selectinload(Book.imagens))
        .where(Book.id_usuario == user_id)
    )
    if not can_view_private:
        query = query.where(Book.disponivel.is_(True))
    books = db.scalars(query.order_by(Book.id_livro)).all()
    return [serialize_book(book) for book in books]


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


@users_router.post("/{user_id}/despromover", response_model=UserResponse)
def demote_writer(
    user_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if current.perfil != UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito ao BackOffice")
    user = db.scalar(select(User).where(User.id_usuario == user_id))
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")
    if user.perfil != UserRole.WRITER or not user.ativo:
        raise HTTPException(status.HTTP_409_CONFLICT, "Somente escritores ativos podem ser despromovidos")

    user.perfil = UserRole.READER
    db.commit()
    db.refresh(user)
    return user


@users_router.patch("/{user_id}/senha", response_model=UserResponse)
def reset_user_password(
    user_id: int,
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if current.perfil != UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito ao BackOffice")
    user = db.scalar(select(User).where(User.id_usuario == user_id))
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")

    user.senha_hash = hash_password(payload.nova_senha)
    # Incrementa a versão da credencial para invalidar as sessões existentes.
    user.credencial_versao += 1
    db.commit()
    db.refresh(user)
    return user


@users_router.patch("/{user_id}/situacao", response_model=UserResponse)
def change_user_situation(
    user_id: int,
    payload: UserSituationRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if current.perfil != UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito ao BackOffice")
    user = db.scalar(select(User).where(User.id_usuario == user_id))
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuario nao encontrado")
    if user.id_usuario == current.id_usuario:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Nao e possivel alterar a propria situacao",
        )
    if user.perfil == UserRole.BACKOFFICE and not payload.ativo:
        active_admins = db.scalar(
            select(func.count(User.id_usuario)).where(
                User.perfil == UserRole.BACKOFFICE,
                User.ativo.is_(True),
                User.id_usuario != user_id,
            )
        )
        if not active_admins:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "E necessario manter ao menos um BackOffice ativo",
            )

    user.ativo = payload.ativo
    # Incrementa a versão da credencial para invalidar as sessões existentes.
    user.credencial_versao += 1
    db.commit()
    db.refresh(user)
    return user