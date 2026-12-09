from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.password_policy import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
    validate_password_strength,
)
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
        min_length=MIN_PASSWORD_LENGTH,
        max_length=MAX_PASSWORD_LENGTH,
        validation_alias=AliasChoices("senha", "Senha"),
    )

    @field_validator("senha")
    @classmethod
    def senha_forte(cls, value: str) -> str:
        error = validate_password_strength(value)
        if error:
            raise ValueError(error)
        return value


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(max_length=100, validation_alias=AliasChoices("login", "Login"))
    senha: str = Field(max_length=MAX_PASSWORD_LENGTH, validation_alias=AliasChoices("senha", "Senha"))


class PasswordChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    senha_atual: str = Field(
        min_length=1,
        max_length=MAX_PASSWORD_LENGTH,
        validation_alias=AliasChoices("senha_atual", "SenhaAtual", "senhaAtual"),
    )
    nova_senha: str = Field(
        min_length=MIN_PASSWORD_LENGTH,
        max_length=MAX_PASSWORD_LENGTH,
        validation_alias=AliasChoices("nova_senha", "NovaSenha", "novaSenha"),
    )

    @field_validator("nova_senha")
    @classmethod
    def nova_senha_forte(cls, value: str) -> str:
        error = validate_password_strength(value)
        if error:
            raise ValueError(error)
        return value


class UserSituationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ativo: bool = Field(validation_alias=AliasChoices("ativo", "Ativo"))


class PasswordResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nova_senha: str = Field(
        min_length=MIN_PASSWORD_LENGTH,
        max_length=MAX_PASSWORD_LENGTH,
        validation_alias=AliasChoices("nova_senha", "NovaSenha", "novaSenha"),
    )

    @field_validator("nova_senha")
    @classmethod
    def nova_senha_forte(cls, value: str) -> str:
        error = validate_password_strength(value)
        if error:
            raise ValueError(error)
        return value


class UserResponse(BaseModel):
    id_usuario: int
    nome: str
    email: str
    login: str
    perfil: UserRole
    ativo: bool

    model_config = ConfigDict(from_attributes=True)


class UserProfileResponse(BaseModel):
    id_usuario: int
    nome: str
    email: str | None = None
    login: str | None = None
    perfil: UserRole
    ativo: bool | None = None
