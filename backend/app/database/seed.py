import os

from sqlalchemy import select

from app.core.security import hash_password
from app.database.base import SessionLocal
from app.models.user import User, UserRole


def seed_admin() -> None:
    login = os.getenv("BACKOFFICE_LOGIN", "admin")
    email = os.getenv("BACKOFFICE_EMAIL", "admin@livros.local")
    password = os.getenv("BACKOFFICE_PASSWORD", "Admin123!")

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
