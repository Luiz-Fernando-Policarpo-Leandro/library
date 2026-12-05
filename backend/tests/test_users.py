from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.exc import IntegrityError

from app.database.base import Base, engine, SessionLocal
from app.database.seed import seed_admin
from app.main import app
from app.models.book import Book, BookImage
from app.models.user import User


client = TestClient(app)


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_admin()


def login(login: str, password: str) -> str:
    response = client.post("/api/auth/login", json={"login": login, "senha": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def image_upload_files(formats: tuple[str, ...]):
    content_types = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp", "GIF": "image/gif"}
    files = []
    for index, image_format in enumerate(formats, start=1):
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color=(25, 80, 140)).save(image_buffer, format=image_format)
        files.append(
            (
                "files",
                (
                    f"cover-{index}.{image_format.lower()}",
                    image_buffer.getvalue(),
                    content_types[image_format],
                ),
            )
        )
    return files


def upload_book_images(token: str, formats: tuple[str, ...] = ("PNG", "PNG", "PNG")):
    response = client.post(
        "/api/books/images",
        files=image_upload_files(formats),
        headers=auth(token),
    )
    assert response.status_code == 201
    return response.json()


def test_register_reader_and_unique_login():
    payload = {"Nome": "Leitor", "Email": "leitor@example.com", "Login": "leitor", "Senha": "Senha123"}
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    assert response.json()["Perfil"] == "LEITOR"
    assert client.post("/api/auth/register", json=payload).status_code == 409
    assert client.post(
        "/api/auth/register",
        json={**payload, "Email": "other@example.com"},
    ).status_code == 409
    assert client.post(
        "/api/auth/register",
        json={**payload, "Login": "other"},
    ).status_code == 409


def test_seed_admin_creates_missing_admin_and_is_idempotent(monkeypatch):
    monkeypatch.setenv("BACKOFFICE_LOGIN", "seed-admin")
    monkeypatch.setenv("BACKOFFICE_EMAIL", "seed-admin@example.com")
    monkeypatch.setenv("BACKOFFICE_PASSWORD", "SeedPassword123")

    db = SessionLocal()
    with db:
        assert db.query(User).filter(User.Login == "seed-admin").first() is None

    seed_admin()
    seed_admin()

    db = SessionLocal()
    with db:
        admins = db.query(User).filter(User.Login == "seed-admin").all()
        assert len(admins) == 1
        assert admins[0].Perfil.value == "BACKOFFICE"
        assert admins[0].Email == "seed-admin@example.com"


def test_database_enforces_foreign_key_constraints():
    with SessionLocal() as db:
        db.add(Book(Nome="Livro", Descricao="Descricao", IDUsuario=-1))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_app_lifespan_creates_tables_and_seeds_admin():
    Base.metadata.drop_all(bind=engine)

    with TestClient(app) as lifespan_client:
        response = lifespan_client.post(
            "/api/auth/login",
            json={"login": "admin", "senha": "Admin123!"},
        )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_public_books_filter_hide_unavailable_and_require_three_images():
    db = SessionLocal()
    backoffice_token = login("admin", "Admin123!")
    writer_payload = {
        "Nome": "Escritora",
        "Email": "escritora@example.com",
        "Login": "escritora",
        "Senha": "Senha123",
    }
    writer_response = client.post("/api/backoffice/escritores", json=writer_payload, headers=auth(backoffice_token))
    assert writer_response.status_code == 201

    invalid = {"Nome": "Incompleto", "Descricao": "Descricao", "Imagens": [{"Caminho": "1.jpg", "Ordem": 1}]}
    writer_token = login("escritora", "Senha123")
    assert client.post("/api/books", json=invalid, headers=auth(writer_token)).status_code == 422
    invalid_paths = {
        "Nome": "Imagem inexistente",
        "Descricao": "Descricao",
        "Imagens": [
            {"Caminho": f"/media/missing-{index}.png", "Ordem": index}
            for index in range(1, 4)
        ],
    }
    assert client.post("/api/books", json=invalid_paths, headers=auth(writer_token)).status_code == 422

    image_records = upload_book_images(writer_token)
    valid = {
        "Nome": "Dom Casmurro",
        "Descricao": "Um romance",
        "Disponivel": True,
        "Imagens": image_records,
    }
    created = client.post("/api/books", json=valid, headers=auth(writer_token))
    assert created.status_code == 201
    assert [
        {"Caminho": image["Caminho"], "Ordem": image["Ordem"]}
        for image in created.json()["Imagens"]
    ] == image_records
    invalid_update = client.patch(
        f"/api/books/{created.json()['IDLivro']}",
        json={"Imagens": [{"Caminho": "replacement.jpg", "Ordem": 1}]},
        headers=auth(writer_token),
    )
    assert invalid_update.status_code == 422
    invalid_image_update = client.patch(
        f"/api/books/{created.json()['IDLivro']}",
        json={
            "Imagens": [
                {"Caminho": f"/media/missing-{index}.png", "Ordem": index}
                for index in range(1, 4)
            ],
        },
        headers=auth(writer_token),
    )
    assert invalid_image_update.status_code == 422
    second_book = {
        **valid,
        "Nome": "Aventuras",
    }
    assert client.post("/api/books", json=second_book, headers=auth(writer_token)).status_code == 201
    assert client.get("/api/books", params={"nome": "Casmurro"}).status_code == 200
    assert client.get("/api/books/autocomplete", params={"q": "Dom"}).status_code == 200
    book_list = client.get("/api/books").json()
    assert [book["Nome"] for book in book_list["items"]] == ["Aventuras", "Dom Casmurro"]
    assert book_list["total"] == 2
    db.close()


def test_upload_book_images_and_use_them_in_a_book():
    backoffice_token = login("admin", "Admin123!")
    writer_payload = {
        "Nome": "Escritor",
        "Email": "upload-writer@example.com",
        "Login": "upload-writer",
        "Senha": "Senha123",
    }
    assert client.post(
        "/api/backoffice/escritores",
        json=writer_payload,
        headers=auth(backoffice_token),
    ).status_code == 201
    writer_token = login("upload-writer", "Senha123")

    files = image_upload_files(("JPEG", "PNG", "WEBP"))

    assert client.post("/api/books/images", files=files).status_code == 401

    reader_payload = {
        "Nome": "Leitor",
        "Email": "upload-reader@example.com",
        "Login": "upload-reader",
        "Senha": "Senha123",
    }
    assert client.post("/api/auth/register", json=reader_payload).status_code == 201
    reader_token = login("upload-reader", "Senha123")
    assert client.post(
        "/api/books/images",
        files=files,
        headers=auth(reader_token),
    ).status_code == 403

    assert client.post(
        "/api/books/images",
        files=[files[0]],
        headers=auth(writer_token),
    ).status_code == 422
    invalid_files = [
        ("files", (f"invalid-{index}.png", b"not an image", "image/png"))
        for index in range(1, 4)
    ]
    assert client.post(
        "/api/books/images",
        files=invalid_files,
        headers=auth(writer_token),
    ).status_code == 422

    assert client.post(
        "/api/books/images",
        files=image_upload_files(("GIF", "GIF", "GIF")),
        headers=auth(writer_token),
    ).status_code == 422

    uploaded = client.post(
        "/api/books/images",
        files=files,
        headers=auth(writer_token),
    )
    assert uploaded.status_code == 201
    image_records = uploaded.json()
    assert len(image_records) == 3
    assert [image["Ordem"] for image in image_records] == [1, 2, 3]
    assert all(image["Caminho"].startswith("/media/") for image in image_records)

    created = client.post(
        "/api/books",
        json={
            "Nome": "Livro com imagens",
            "Descricao": "Imagens armazenadas no servidor",
            "Imagens": image_records,
        },
        headers=auth(writer_token),
    )
    assert created.status_code == 201
    assert [
        {"Caminho": image["Caminho"], "Ordem": image["Ordem"]}
        for image in created.json()["Imagens"]
    ] == image_records

    expected_content_types = ("image/jpeg", "image/png", "image/webp")
    with TestClient(app) as media_client:
        for image_record, expected_content_type in zip(image_records, expected_content_types):
            image_response = media_client.get(image_record["Caminho"])
            assert image_response.status_code == 200
            assert image_response.headers["content-type"] == expected_content_type
            with Image.open(BytesIO(image_response.content)) as saved_image:
                assert saved_image.size == (2, 2)


def test_reader_favorites_and_writer_cannot_edit_other_book():
    from app.core.security import hash_password

    db = SessionLocal()
    writer = User(
        Nome="Autor A",
        Email="a@example.com",
        Login="autor-a",
        SenhaHash=hash_password("Senha123"),
        Perfil="ESCRITOR",
    )
    reader = User(
        Nome="Leitor",
        Email="l@example.com",
        Login="leitor",
        SenhaHash=hash_password("Senha123"),
        Perfil="LEITOR",
    )
    other_writer = User(
        Nome="Autor B",
        Email="b@example.com",
        Login="autor-b",
        SenhaHash=hash_password("Senha123"),
        Perfil="ESCRITOR",
    )
    db.add_all([writer, reader, other_writer])
    db.commit()

    book = Book(Nome="Livro", Descricao="Descricao", Disponivel=True, IDUsuario=writer.IDUsuario)
    db.add(book)
    db.flush()
    db.add_all([
        BookImage(IDLivro=book.IDLivro, Caminho=f"{i}.jpg", Ordem=i)
        for i in range(1, 4)
    ])
    db.commit()
    book_id = book.IDLivro
    db.close()

    reader_token = login("leitor", "Senha123")
    assert client.put(f"/api/favorites/{book_id}", headers=auth(reader_token)).status_code == 204
    assert client.put(f"/api/favorites/{book_id}", headers=auth(reader_token)).status_code == 204
    assert len(client.get("/api/favorites", headers=auth(reader_token)).json()) == 1
    assert client.delete(f"/api/favorites/{book_id}", headers=auth(reader_token)).status_code == 204

    other_token = login("autor-b", "Senha123")
    assert client.patch(
        f"/api/books/{book_id}",
        json={"Nome": "Outro"},
        headers=auth(other_token),
    ).status_code == 403