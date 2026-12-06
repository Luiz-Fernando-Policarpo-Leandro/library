from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.base import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserResponse
from app.services.user_service import DuplicateUserError, create_user

router = APIRouter(prefix="/api/backoffice/escritores", tags=["BackOffice"])


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_writer(payload: UserCreate, db: Session = Depends(get_db),
                  current: User = Depends(get_current_user)):
    if current.perfil != UserRole.BACKOFFICE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito ao BackOffice")
    try:
        return create_user(
            db,
            name=payload.nome,
            email=str(payload.email),
            login=payload.login,
            password=payload.senha,
            role=UserRole.WRITER,
        )
    except DuplicateUserError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Login ou e-mail ja cadastrado")