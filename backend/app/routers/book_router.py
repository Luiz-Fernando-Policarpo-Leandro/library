from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import get_current_user, get_optional_current_user
from app.database.base import get_db
from app.models.book import Book, BookImage
from app.models.favorite import Favorite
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


def user_can_favorite(user: User | None) -> bool:
    return user is not None and user.perfil in (UserRole.READER, UserRole.WRITER)


def serialize_book(book: Book, *, favorited: bool = False) -> BookResponse:
    return BookResponse(
        id_livro=book.id_livro,
        nome=book.nome,
        descricao=book.descricao,
        disponivel=book.disponivel,
        favorito=favorited,
        autor={"id_usuario": book.autor.id_usuario, "nome": book.autor.nome},
        imagens=[
            {"id_imagem_livro": image.id_imagem_livro, "caminho": image.caminho, "ordem": image.ordem}
            for image in book.imagens
        ],
        criado_em=book.criado_em,
        atualizado_em=book.atualizado_em,
    )


def validate_book_images(images: list[BookImageCreate]) -> None:
    if any(not is_valid_uploaded_image_path(image.caminho) for image in images):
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
    if current.perfil not in (UserRole.WRITER, UserRole.BACKOFFICE):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Somente escritores podem enviar imagens")
    if not 1 <= len(files) <= MAX_IMAGES_PER_UPLOAD:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Envie entre 1 e {MAX_IMAGES_PER_UPLOAD} imagens",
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
        UploadedBookImageResponse(caminho=path, ordem=order)
        for order, path in enumerate(image_paths, start=1)
    ]


@router.get("", response_model=BookListResponse)
def list_public_books(nome: str | None = None, autor: str | None = None,
                      page: int = Query(default=1, ge=1),
                      size: int = Query(default=20, ge=1, le=100),
                      db: Session = Depends(get_db),
                      current: User | None = Depends(get_optional_current_user)):
    filters = [Book.disponivel.is_(True), User.perfil != UserRole.READER, User.ativo]
    if nome:
        filters.append(Book.nome.ilike(f"%{nome}%"))
    if autor:
        filters.append(User.nome.ilike(f"%{autor}%"))
    total = db.scalar(
        select(func.count(Book.id_livro))
        .select_from(Book)
        .join(User, Book.id_usuario == User.id_usuario)
        .where(*filters)
    ) or 0
    books = db.scalars(
        select(Book)
        .join(User, Book.id_usuario == User.id_usuario)
        .where(*filters)
        .options(selectinload(Book.autor), selectinload(Book.imagens))
        .order_by(Book.nome, Book.id_livro)
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    favorite_ids = set()
    if current is not None and user_can_favorite(current) and books:
        favorite_ids = set(
            db.scalars(
                select(Favorite.id_livro).where(
                    Favorite.id_usuario == current.id_usuario,
                    Favorite.id_livro.in_([book.id_livro for book in books]),
                )
            ).all()
        )
    return {
        "items": [
            serialize_book(book, favorited=book.id_livro in favorite_ids)
            for book in books
        ],
        "total": total,
        "page": page,
        "size": size,
    }


@router.get("/autocomplete", response_model=list[BookSuggestionResponse])
def autocomplete(q: str = Query(min_length=1), limit: int = Query(default=10, ge=1, le=20),
                 db: Session = Depends(get_db)):
    books = db.scalars(
        select(Book)
        .join(User, Book.id_usuario == User.id_usuario)
        .where(
            Book.disponivel.is_(True),
            or_(Book.nome.ilike(f"%{q}%"), User.nome.ilike(f"%{q}%")),
        )
        .options(selectinload(Book.autor))
        .order_by(Book.nome, Book.id_livro)
        .limit(limit)
    ).all()
    return [{"id_livro": book.id_livro, "nome": book.nome, "autor": book.autor.nome} for book in books]


@router.get("/mine", response_model=list[BookResponse])
def list_my_books(db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    if current.perfil not in (UserRole.WRITER, UserRole.BACKOFFICE):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito a escritores")
    query = select(Book).options(selectinload(Book.autor), selectinload(Book.imagens))
    if current.perfil == UserRole.WRITER:
        query = query.where(Book.id_usuario == current.id_usuario)
    books = db.scalars(query.order_by(Book.id_livro)).all()
    return [serialize_book(book) for book in books]


@router.get("/{book_id}", response_model=BookResponse)
def get_book(
    book_id: int,
    db: Session = Depends(get_db),
    current: User | None = Depends(get_optional_current_user),
):
    book = db.scalar(
        select(Book)
        .options(selectinload(Book.autor), selectinload(Book.imagens))
        .where(Book.id_livro == book_id)
    )
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Livro nao encontrado")

    can_view_unavailable = current is not None and (
        current.perfil == UserRole.BACKOFFICE
        or (
            current.perfil == UserRole.WRITER
            and current.id_usuario == book.id_usuario
        )
    )
    if not book.disponivel and not can_view_unavailable:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Livro nao encontrado")

    is_favorite = False
    if current is not None and user_can_favorite(current):
        is_favorite = db.get(Favorite, (current.id_usuario, book_id)) is not None
    return serialize_book(book, favorited=is_favorite)


@router.post("", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, db: Session = Depends(get_db),
                current: User = Depends(get_current_user)):
    if current.perfil not in (UserRole.WRITER, UserRole.BACKOFFICE):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Somente escritores podem publicar")
    validate_book_images(payload.imagens)
    author_id = current.id_usuario
    if current.perfil == UserRole.BACKOFFICE:
        if payload.id_usuario is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "id_usuario do escritor e obrigatorio")
        author_id = payload.id_usuario
    elif payload.id_usuario is not None and payload.id_usuario != current.id_usuario:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Escritores so podem publicar em nome proprio")
    author = db.scalar(
        select(User).where(
            User.id_usuario == author_id,
            User.perfil == UserRole.WRITER,
            User.ativo.is_(True),
        )
    )
    if author is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Autor deve ser um escritor ativo")
    book = Book(
        nome=payload.nome,
        descricao=payload.descricao,
        disponivel=payload.disponivel,
        id_usuario=author_id,
    )
    db.add(book)
    db.flush()
    for image in payload.imagens:
        db.add(BookImage(id_livro=book.id_livro, caminho=image.caminho, ordem=image.ordem))
    db.commit()
    db.refresh(book)
    return serialize_book(book)


@router.patch("/{book_id}", response_model=BookResponse)
def update_book(book_id: int, payload: BookUpdate, db: Session = Depends(get_db),
                current: User = Depends(get_current_user)):
    book = db.scalar(
        select(Book)
        .with_for_update()
        .options(selectinload(Book.autor), selectinload(Book.imagens))
        .where(Book.id_livro == book_id)
    )
    if book is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Livro nao encontrado")
    if current.perfil == UserRole.WRITER and book.id_usuario != current.id_usuario:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Voce nao pode editar livro de outro escritor")
    if current.perfil == UserRole.READER:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito a escritores e BackOffice")
    was_available = book.disponivel
    if payload.imagens is not None:
        validate_book_images(payload.imagens)
        db.execute(delete(BookImage).where(BookImage.id_livro == book_id))
        for image in payload.imagens:
            db.add(BookImage(id_livro=book_id, caminho=image.caminho, ordem=image.ordem))
    for field in ("nome", "descricao", "disponivel"):
        value = getattr(payload, field)
        if value is not None:
            setattr(book, field, value)
    if was_available and payload.disponivel is False:
        db.execute(delete(Favorite).where(Favorite.id_livro == book_id))
    db.commit()
    db.refresh(book)
    return serialize_book(book)
