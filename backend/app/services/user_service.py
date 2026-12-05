from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User, UserRole


class DuplicateUserError(Exception):
    pass


def create_user(
    db: Session,
    *,
    name: str,
    email: str,
    login: str,
    password: str,
    role: UserRole,
) -> User:
    existing_user_id = db.scalar(
        select(User.IDUsuario).where(or_(User.Email == email, User.Login == login))
    )
    if existing_user_id is not None:
        raise DuplicateUserError

    user = User(
        Nome=name,
        Email=email,
        Login=login,
        SenhaHash=hash_password(password),
        Perfil=role,
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        existing_user_id = db.scalar(
            select(User.IDUsuario).where(or_(User.Email == email, User.Login == login))
        )
        if existing_user_id is not None:
            raise DuplicateUserError from error
        raise

    db.refresh(user)
    return user
