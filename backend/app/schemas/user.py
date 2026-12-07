from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserRole


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str = Field(min_length=1, max_length=150, validation_alias=AliasChoices("nome", "Nome"))
    email: EmailStr = Field(validation_alias=AliasChoices("email", "Email"))
    login: str = Field(
        min_length=3,
        max_length=100,
        validation_alias=AliasChoices("login", "Login"),
    )
    senha: str = Field(
        min_length=6,
        max_length=128,
        validation_alias=AliasChoices("senha", "Senha"),
    )


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(validation_alias=AliasChoices("login", "Login"))
    senha: str = Field(validation_alias=AliasChoices("senha", "Senha"))


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    id_usuario: int
    nome: str
    email: str
    login: str
    perfil: UserRole
    ativo: bool


class UserResponse(BaseModel):
    id_usuario: int
    nome: str
    email: str
    login: str
    perfil: UserRole
    ativo: bool

    model_config = ConfigDict(from_attributes=True)