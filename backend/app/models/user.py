import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utc_now_naive
from app.database.base import Base


class UserRole(str, enum.Enum):
    READER = "LEITOR"
    WRITER = "ESCRITOR"
    BACKOFFICE = "BACKOFFICE"


class User(Base):
    __tablename__ = "usuarios"

    IDUsuario: Mapped[int] = mapped_column(primary_key=True)
    Nome: Mapped[str] = mapped_column(String(150))
    Email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    Login: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    SenhaHash: Mapped[str] = mapped_column(String(255))
    Perfil: Mapped[UserRole] = mapped_column(
        Enum(UserRole, values_callable=lambda roles: [role.value for role in roles], name="perfilusuario"),
        default=UserRole.READER,
    )
    Ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    CriadoEm: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)

    livros = relationship("Book", back_populates="autor")
    favoritos = relationship("Favorite", back_populates="usuario", cascade="all, delete-orphan")