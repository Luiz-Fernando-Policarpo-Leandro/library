from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserRole


class UserCreate(BaseModel):
    Nome: str = Field(min_length=1, max_length=150)
    Email: EmailStr
    Login: str = Field(min_length=3, max_length=100)
    Senha: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    login: str
    senha: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    IDUsuario: int
    Nome: str
    Email: str
    Login: str
    Perfil: UserRole
    Ativo: bool

    model_config = {"from_attributes": True}