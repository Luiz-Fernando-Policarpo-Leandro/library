from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utc_now
from app.database.base import Base


class Favorite(Base):
    __tablename__ = "Favorito"

    id_usuario: Mapped[int] = mapped_column(
        "IDUsuario",
        ForeignKey("Usuario.IDUsuario", name="FK_Favorito_Usuario"),
        primary_key=True,
    )
    id_livro: Mapped[int] = mapped_column(
        "IDLivro",
        ForeignKey("Livro.IDLivro", name="FK_Favorito_Livro"),
        primary_key=True,
    )
    criado_em: Mapped[datetime] = mapped_column(
        "CriadoEm",
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.current_timestamp(),
    )

    usuario = relationship("User", back_populates="favoritos")
    livro = relationship("Book", back_populates="favoritos")