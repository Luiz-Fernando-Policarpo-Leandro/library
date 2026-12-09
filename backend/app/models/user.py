import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Identity,
    Integer,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utc_now
from app.database.base import Base


class UserRole(str, enum.Enum):
    READER = "LEITOR"
    WRITER = "ESCRITOR"
    BACKOFFICE = "BACKOFFICE"


class User(Base):
    __tablename__ = "Usuario"
    __table_args__ = (
        UniqueConstraint("Email", name="UK_Usuario_Email"),
        UniqueConstraint("Login", name="UK_Usuario_Login"),
    )

    id_usuario: Mapped[int] = mapped_column(
        "IDUsuario",
        Identity(always=True),
        primary_key=True,
    )
    nome: Mapped[str] = mapped_column("Nome", String(150))
    email: Mapped[str] = mapped_column("Email", String(255))
    login: Mapped[str] = mapped_column("Login", String(100))
    senha_hash: Mapped[str] = mapped_column("SenhaHash", String(255))
    perfil: Mapped[UserRole] = mapped_column(
        "Perfil",
        Enum(UserRole, values_callable=lambda roles: [role.value for role in roles], name="PerfilUsuario"),
        default=UserRole.READER,
    )
    ativo: Mapped[bool] = mapped_column("Ativo", Boolean, default=True, server_default=text("TRUE"))
    credencial_versao: Mapped[int] = mapped_column(
        "CredencialVersao",
        Integer,
        default=1,
        server_default=text("1"),
    )
    criado_em: Mapped[datetime] = mapped_column(
        "CriadoEm",
        DateTime(timezone=True),
        default=utc_now,
        server_default=func.current_timestamp(),
    )

    livros = relationship("Book", back_populates="autor")
    favoritos = relationship("Favorite", back_populates="usuario", cascade="all, delete-orphan")