from datetime import datetime
from typing import Self

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_validator


class ApiSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BookImageCreate(ApiSchema):
    caminho: str = Field(
        min_length=1,
        validation_alias=AliasChoices("caminho", "Caminho"),
    )
    ordem: int = Field(ge=1, validation_alias=AliasChoices("ordem", "Ordem"))


class UploadedBookImageResponse(ApiSchema):
    caminho: str
    ordem: int


class BookCreate(ApiSchema):
    nome: str = Field(
        min_length=1,
        max_length=150,
        validation_alias=AliasChoices("nome", "Nome"),
    )
    descricao: str = Field(min_length=1, validation_alias=AliasChoices("descricao", "Descricao"))
    disponivel: bool = Field(
        default=True,
        validation_alias=AliasChoices("disponivel", "Disponivel"),
    )
    imagens: list[BookImageCreate] = Field(
        min_length=3,
        validation_alias=AliasChoices("imagens", "Imagens"),
    )
    id_usuario: int | None = Field(
        default=None,
        validation_alias=AliasChoices("id_usuario", "IDUsuario"),
    )

    @model_validator(mode="after")
    def unique_image_orders(self) -> Self:
        orders = [image.ordem for image in self.imagens]
        if len(orders) != len(set(orders)):
            raise ValueError("A ordem das imagens não pode se repetir")
        return self


class BookUpdate(ApiSchema):
    nome: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
        validation_alias=AliasChoices("nome", "Nome"),
    )
    descricao: str | None = Field(
        default=None,
        min_length=1,
        validation_alias=AliasChoices("descricao", "Descricao"),
    )
    disponivel: bool | None = Field(
        default=None,
        validation_alias=AliasChoices("disponivel", "Disponivel"),
    )
    imagens: list[BookImageCreate] | None = Field(
        default=None,
        min_length=3,
        validation_alias=AliasChoices("imagens", "Imagens"),
    )

    @model_validator(mode="after")
    def unique_image_orders(self) -> Self:
        if self.imagens is not None:
            orders = [image.ordem for image in self.imagens]
            if len(orders) != len(set(orders)):
                raise ValueError("A ordem das imagens não pode se repetir")
        return self


class BookImageResponse(ApiSchema):
    id_imagem_livro: int
    caminho: str
    ordem: int


class AuthorResponse(ApiSchema):
    id_usuario: int
    nome: str


class BookResponse(ApiSchema):
    id_livro: int
    nome: str
    descricao: str
    disponivel: bool
    favorito: bool = False
    autor: AuthorResponse
    imagens: list[BookImageResponse]
    criado_em: datetime
    atualizado_em: datetime


class BookListResponse(ApiSchema):
    items: list[BookResponse]
    total: int
    page: int
    size: int


class BookSuggestionResponse(ApiSchema):
    id_livro: int
    nome: str
    autor: str
