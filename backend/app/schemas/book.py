from datetime import datetime

from pydantic import BaseModel, Field


class BookImageCreate(BaseModel):
    Caminho: str = Field(min_length=1, max_length=500)
    Ordem: int = Field(ge=1)


class UploadedBookImageResponse(BaseModel):
    Caminho: str
    Ordem: int


class BookCreate(BaseModel):
    Nome: str = Field(min_length=1, max_length=200)
    Descricao: str = Field(min_length=1)
    Disponivel: bool = True
    Imagens: list[BookImageCreate] = Field(min_length=3)
    IDUsuario: int | None = None


class BookUpdate(BaseModel):
    Nome: str | None = Field(default=None, min_length=1, max_length=200)
    Descricao: str | None = Field(default=None, min_length=1)
    Disponivel: bool | None = None
    Imagens: list[BookImageCreate] | None = Field(default=None, min_length=3)


class BookImageResponse(BaseModel):
    IDImagemLivro: int
    Caminho: str
    Ordem: int


class AuthorResponse(BaseModel):
    IDUsuario: int
    Nome: str


class BookResponse(BaseModel):
    IDLivro: int
    Nome: str
    Descricao: str
    Disponivel: bool
    Autor: AuthorResponse
    Imagens: list[BookImageResponse]
    CriadoEm: datetime
    AtualizadoEm: datetime


class BookListResponse(BaseModel):
    items: list[BookResponse]
    total: int
    page: int
    size: int


class BookSuggestionResponse(BaseModel):
    IDLivro: int
    Nome: str
    Autor: str
