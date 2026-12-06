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
        select(User.id_usuario).where(or_(User.email == email, User.login == login))
    )
    if existing_user_id is not None:
        raise DuplicateUserError

    user = User(
        nome=name,
        email=email,
        login=login,
        senha_hash=hash_password(password),
        perfil=role,
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        existing_user_id = db.scalar(
            select(User.id_usuario).where(or_(User.email == email, User.login == login))
        )
        if existing_user_id is not None:
            raise DuplicateUserError from error
        raise

    db.refresh(user)
    return user
