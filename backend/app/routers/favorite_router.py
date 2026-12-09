from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.security import get_current_user
from app.database.base import get_db
from app.models.book import Book
from app.models.favorite import Favorite
from app.models.user import User, UserRole
from app.routers.book_router import serialize_book
from app.schemas.book import BookResponse

router = APIRouter(prefix="/api/favorites", tags=["Favoritos"])


@router.get("", response_model=list[BookResponse])
def list_favorites(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    if current.perfil == UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "BackOffice nao pode gerenciar favoritos")
    favorites = db.scalars(
        select(Favorite)
        .join(Favorite.livro)
        .where(Favorite.id_usuario == current.id_usuario, Book.disponivel.is_(True))
        .options(
            selectinload(Favorite.livro).selectinload(Book.autor),
            selectinload(Favorite.livro).selectinload(Book.imagens),
        )
        .order_by(Favorite.criado_em.desc(), Favorite.id_livro)
    ).all()
    return [serialize_book(favorite.livro, favorited=True) for favorite in favorites]


@router.put("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def add_favorite(book_id: int, db: Session = Depends(get_db),
                 current: User = Depends(get_current_user)):
    if current.perfil == UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "BackOffice nao pode favoritar")
    book = db.scalar(
        select(Book)
        .where(Book.id_livro == book_id, Book.disponivel.is_(True))
        .with_for_update()
    )
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Livro disponivel nao encontrado")
    favorite = db.get(Favorite, (current.id_usuario, book_id))
    if favorite is not None:
        return None
    db.add(Favorite(id_usuario=current.id_usuario, id_livro=book_id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        favorite = db.get(Favorite, (current.id_usuario, book_id))
        if favorite is None:
            raise
    return None


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_favorite(book_id: int, db: Session = Depends(get_db),
                    current: User = Depends(get_current_user)):
    if current.perfil == UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "BackOffice nao pode desfavoritar")
    favorite = db.get(Favorite, (current.id_usuario, book_id))
    if favorite is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Favorito nao encontrado")
    db.delete(favorite)
    db.commit()
    return None
