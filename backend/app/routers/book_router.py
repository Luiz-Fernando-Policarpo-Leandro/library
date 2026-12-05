from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import get_current_user
from app.database.base import get_db
from app.models.book import Book, BookImage
from app.models.user import User, UserRole
from app.services.image_storage import (
    MAX_IMAGE_SIZE_BYTES,
    MAX_IMAGES_PER_UPLOAD,
    MAX_TOTAL_UPLOAD_BYTES,
    MAX_TOTAL_IMAGE_PIXELS,
    InvalidImageError,
    is_valid_uploaded_image_path,
    normalize_image,
    save_images,
)
from app.schemas.book import (
    BookCreate,
    BookImageCreate,
    BookListResponse,
    BookResponse,
    BookSuggestionResponse,
    BookUpdate,
    UploadedBookImageResponse,
)

router = APIRouter(prefix="/api/books", tags=["Livros"])


def serialize_book(book: Book) -> BookResponse:
    return BookResponse(
        IDLivro=book.IDLivro,
        Nome=book.Nome,
        Descricao=book.Descricao,
        Disponivel=book.Disponivel,
        Autor={"IDUsuario": book.autor.IDUsuario, "Nome": book.autor.Nome},
        Imagens=[
            {"IDImagemLivro": image.IDImagemLivro, "Caminho": image.Caminho, "Ordem": image.Ordem}
            for image in book.imagens
        ],
        CriadoEm=book.CriadoEm,
        AtualizadoEm=book.AtualizadoEm,
    )


def validate_book_images(images: list[BookImageCreate]) -> None:
    if any(not is_valid_uploaded_image_path(image.Caminho) for image in images):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "As imagens devem existir no armazenamento e estar em formato JPEG, PNG ou WebP",
        )


@router.post(
    "/images",
    response_model=list[UploadedBookImageResponse],
    status_code=status.HTTP_201_CREATED,
)
def upload_book_images(
    files: list[UploadFile] = File(...),
    current: User = Depends(get_current_user),
):
    if current.Perfil not in (UserRole.WRITER, UserRole.BACKOFFICE):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Somente escritores podem enviar imagens")
    if not 3 <= len(files) <= MAX_IMAGES_PER_UPLOAD:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Envie entre 3 e {MAX_IMAGES_PER_UPLOAD} imagens",
        )

    total_size = 0
    total_pixels = 0
    normalized_images: list[tuple[bytes, str]] = []
    for file in files:
        content = file.file.read(MAX_IMAGE_SIZE_BYTES + 1)
        if len(content) > MAX_IMAGE_SIZE_BYTES:
            raise HTTPException(
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                "Cada imagem deve ter no maximo 10 MiB",
            )
        total_size += len(content)
        if total_size > MAX_TOTAL_UPLOAD_BYTES:
            raise HTTPException(
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                "O envio nao pode exceder 30 MiB no total",
            )
        try:
            image_content, extension, image_pixels = normalize_image(content)
        except InvalidImageError as error:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
        total_pixels += image_pixels
        if total_pixels > MAX_TOTAL_IMAGE_PIXELS:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "A resolucao total das imagens excede o limite permitido",
            )
        normalized_images.append((image_content, extension))

    try:
        image_paths = save_images(normalized_images)
    except OSError as error:
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Nao foi possivel salvar as imagens",
        ) from error

    return [
        UploadedBookImageResponse(Caminho=path, Ordem=order)
        for order, path in enumerate(image_paths, start=1)
    ]


@router.get("", response_model=BookListResponse)
def list_public_books(nome: str | None = None, autor: str | None = None,
                      page: int = Query(default=1, ge=1),
                      size: int = Query(default=20, ge=1, le=100),
                      db: Session = Depends(get_db)):
    filters = [Book.Disponivel.is_(True)]
    if nome:
        filters.append(Book.Nome.ilike(f"%{nome}%"))
    if autor:
        filters.append(User.Nome.ilike(f"%{autor}%"))
    total = db.scalar(
        select(func.count(Book.IDLivro))
        .select_from(Book)
        .join(User, Book.IDUsuario == User.IDUsuario)
        .where(*filters)
    ) or 0
    books = db.scalars(
        select(Book)
        .join(User, Book.IDUsuario == User.IDUsuario)
        .where(*filters)
        .options(selectinload(Book.autor), selectinload(Book.imagens))
        .order_by(Book.Nome, Book.IDLivro)
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    return {"items": [serialize_book(book) for book in books], "total": total, "page": page, "size": size}


@router.get("/autocomplete", response_model=list[BookSuggestionResponse])
def autocomplete(q: str = Query(min_length=1), limit: int = Query(default=10, ge=1, le=20),
                 db: Session = Depends(get_db)):
    books = db.scalars(
        select(Book)
        .join(User, Book.IDUsuario == User.IDUsuario)
        .where(
            Book.Disponivel.is_(True),
            or_(Book.Nome.ilike(f"%{q}%"), User.Nome.ilike(f"%{q}%")),
        )
        .options(selectinload(Book.autor))
        .order_by(Book.Nome, Book.IDLivro)
        .limit(limit)
    ).all()
    return [{"IDLivro": book.IDLivro, "Nome": book.Nome, "Autor": book.autor.Nome} for book in books]


@router.get("/mine", response_model=list[BookResponse])
def list_my_books(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    if current.Perfil not in (UserRole.WRITER, UserRole.BACKOFFICE):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito a escritores")
    query = select(Book).options(selectinload(Book.autor), selectinload(Book.imagens))
    if current.Perfil == UserRole.WRITER:
        query = query.where(Book.IDUsuario == current.IDUsuario)
    books = db.scalars(query.order_by(Book.IDLivro)).all()
    return [serialize_book(book) for book in books]


@router.post("", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, db: Session = Depends(get_db),
                current: User = Depends(get_current_user)):
    if current.Perfil not in (UserRole.WRITER, UserRole.BACKOFFICE):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Somente escritores podem publicar")
    validate_book_images(payload.Imagens)
    author_id = current.IDUsuario
    if current.Perfil == UserRole.BACKOFFICE:
        if payload.IDUsuario is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "IDUsuario do escritor e obrigatorio")
        author_id = payload.IDUsuario
    author = db.scalar(
        select(User).where(
            User.IDUsuario == author_id,
            User.Perfil == UserRole.WRITER,
            User.Ativo.is_(True),
        )
    )
    if author is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Autor deve ser um escritor ativo")
    book = Book(
        Nome=payload.Nome,
        Descricao=payload.Descricao,
        Disponivel=payload.Disponivel,
        IDUsuario=author_id,
    )
    db.add(book)
    db.flush()
    for image in payload.Imagens:
        db.add(BookImage(IDLivro=book.IDLivro, Caminho=image.Caminho, Ordem=image.Ordem))
    db.commit()
    db.refresh(book)
    return serialize_book(book)


@router.patch("/{book_id}", response_model=BookResponse)
def update_book(book_id: int, payload: BookUpdate, db: Session = Depends(get_db),
                current: User = Depends(get_current_user)):
    book = db.scalar(
        select(Book)
        .options(selectinload(Book.autor), selectinload(Book.imagens))
        .where(Book.IDLivro == book_id)
    )
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Livro nao encontrado")
    if current.Perfil == UserRole.WRITER and book.IDUsuario != current.IDUsuario:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Voce nao pode editar livro de outro escritor")
    if current.Perfil == UserRole.READER:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito a escritores e BackOffice")
    if payload.Imagens is not None:
        validate_book_images(payload.Imagens)
        db.execute(delete(BookImage).where(BookImage.IDLivro == book_id))
        for image in payload.Imagens:
            db.add(BookImage(IDLivro=book_id, Caminho=image.Caminho, Ordem=image.Ordem))
    for field in ("Nome", "Descricao", "Disponivel"):
        value = getattr(payload, field)
        if value is not None:
            setattr(book, field, value)
    db.commit()
    db.refresh(book)
    return serialize_book(book)
