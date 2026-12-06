from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utc_now_naive
from app.database.base import Base


class Book(Base):
    __tablename__ = "livros"

    IDLivro: Mapped[int] = mapped_column(primary_key=True)
    Nome: Mapped[str] = mapped_column(String(200), index=True)
    Descricao: Mapped[str] = mapped_column(Text)
    Disponivel: Mapped[bool] = mapped_column(Boolean, default=True)
    IDUsuario: Mapped[int] = mapped_column(ForeignKey("usuarios.IDUsuario"), index=True)
    CriadoEm: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
    AtualizadoEm: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive, onupdate=utc_now_naive)

    autor = relationship("User", back_populates="livros")
    imagens = relationship(
        "BookImage",
        back_populates="livro",
        cascade="all, delete-orphan",
        order_by="BookImage.Ordem",
    )
    favoritos = relationship("Favorite", back_populates="livro", cascade="all, delete-orphan")


class BookImage(Base):
    __tablename__ = "imagens_livro"

    IDImagemLivro: Mapped[int] = mapped_column(primary_key=True)
    IDLivro: Mapped[int] = mapped_column(ForeignKey("livros.IDLivro"), index=True)
    Caminho: Mapped[str] = mapped_column(String(500))
    Ordem: Mapped[int] = mapped_column(Integer)

    livro = relationship("Book", back_populates="imagens")