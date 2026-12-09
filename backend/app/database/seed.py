import os

from sqlalchemy import select

from app.core.password_policy import validate_password_strength
from app.core.security import IS_PRODUCTION, hash_password
from app.database.base import SessionLocal
from app.models.user import User, UserRole

_DEVELOPMENT_DEFAULT_PASSWORD = "Admin123!"


def _resolve_admin_password() -> str:
    password = os.getenv("BACKOFFICE_PASSWORD", "").strip()

    if not password:
        if IS_PRODUCTION:
            raise RuntimeError(
                "BACKOFFICE_PASSWORD não configurado. Defina uma senha forte "
                "para o BackOffice antes de iniciar a API em produção."
            )
        return _DEVELOPMENT_DEFAULT_PASSWORD

    if IS_PRODUCTION:
        error = validate_password_strength(password)
        if error:
            raise RuntimeError(f"BACKOFFICE_PASSWORD inválido: {error}")

    return password


def seed_admin() -> None:
    login = os.getenv("BACKOFFICE_LOGIN", "admin")
    email = os.getenv("BACKOFFICE_EMAIL", "admin@livros.local")
    password = _resolve_admin_password()

    with SessionLocal() as db:
        admin = db.scalar(select(User).where(User.login == login))
        if admin is not None:
            if admin.perfil != UserRole.BACKOFFICE:
                raise RuntimeError(f"The configured admin login '{login}' belongs to a non-admin user")
            return

        db.add(
            User(
                nome="Administrador",
                email=email,
                login=login,
                senha_hash=hash_password(password),
                perfil=UserRole.BACKOFFICE,
            )
        )
        db.commit()
