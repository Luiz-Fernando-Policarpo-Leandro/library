from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utc_now
from app.database.base import Base


class Book(Base):
    __tablename__ = "Livro"

    id_livro: Mapped[int] = mapped_column("IDLivro", Identity(always=True), primary_key=True)
    nome: Mapped[str] = mapped_column("Nome", String(150))
    descricao: Mapped[str] = mapped_column("Descricao", Text)
    disponivel: Mapped[bool] = mapped_column(
        "Disponivel",
        Boolean,
        default=True,
        server_default=text("TRUE"),
    )
    id_usuario: Mapped[int] = mapped_column(
        "IDUsuario",
        ForeignKey("Usuario.IDUsuario", name="FK_Livro_Usuario"),
    )
    criado_em: Mapped[datetime] = mapped_column(
        "CriadoEm",
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.current_timestamp(),
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        "AtualizadoEm",
        DateTime(timezone=True),
        default=utc_now,
        onupdate=func.current_timestamp(),
        server_default=func.current_timestamp(),
    )

    autor = relationship("User", back_populates="livros")
    imagens = relationship(
        "BookImage",
        back_populates="livro",
        cascade="all, delete-orphan",
        order_by="BookImage.ordem",
    )
    favoritos = relationship("Favorite", back_populates="livro", cascade="all, delete-orphan")


class BookImage(Base):
    __tablename__ = "ImagemLivro"
    __table_args__ = (UniqueConstraint("IDLivro", "Ordem", name="UK_ImagemLivro_Ordem"),)

    id_imagem_livro: Mapped[int] = mapped_column(
        "IDImagemLivro",
        Identity(always=True),
        primary_key=True,
    )
    id_livro: Mapped[int] = mapped_column(
        "IDLivro",
        ForeignKey("Livro.IDLivro", name="FK_ImagemLivro_Livro", ondelete="CASCADE"),
    )
    caminho: Mapped[str] = mapped_column("Caminho", Text)
    ordem: Mapped[int] = mapped_column("Ordem", Integer)

    livro = relationship("Book", back_populates="imagens")