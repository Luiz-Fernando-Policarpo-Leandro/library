from datetime import datetime

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utc_now_naive
from app.database.base import Base


class Favorite(Base):
    __tablename__ = "favoritos"

    IDUsuario: Mapped[int] = mapped_column(ForeignKey("usuarios.IDUsuario"), primary_key=True)
    IDLivro: Mapped[int] = mapped_column(ForeignKey("livros.IDLivro"), primary_key=True)
    CriadoEm: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)

    usuario = relationship("User", back_populates="favoritos")
    livro = relationship("Book", back_populates="favoritos")