from io import BytesIO

import pytest
from sqlalchemy import text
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
    payload = {"nome": "Leitor", "email": "leitor@example.com", "login": "leitor", "senha": "Senha123"}
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    assert response.json()["perfil"] == "LEITOR"
    assert client.post("/api/auth/register", json=payload).status_code == 409
    assert client.post(
        "/api/auth/register",
        json={**payload, "email": "other@example.com"},
    ).status_code == 409
    assert client.post(
        "/api/auth/register",
        json={**payload, "login": "other"},
    ).status_code == 409
    login_response = client.post(
        "/api/auth/login",
        json={"login": "leitor", "senha": "Senha123"},
    )
    assert login_response.status_code == 200
    assert login_response.json()["nome"] == "Leitor"
    assert login_response.json()["perfil"] == "LEITOR"
    assert login_response.json()["email"] == "leitor@example.com"
    assert login_response.json()["login"] == "leitor"
    assert login_response.json()["ativo"] is True
    assert login_response.json()["id_usuario"] > 0
    uppercase_response = client.post(
        "/api/auth/register",
        json={"Nome": "Uppercase", "Email": "upper@example.com", "Login": "upper", "Senha": "Senha123"},
    )
    assert uppercase_response.status_code == 201
    assert uppercase_response.json()["nome"] == "Uppercase"
    assert client.post(
        "/api/auth/login",
        json={"Login": "upper", "Senha": "Senha123"},
    ).status_code == 200


def test_seed_admin_creates_missing_admin_and_is_idempotent(monkeypatch):
    monkeypatch.setenv("BACKOFFICE_LOGIN", "seed-admin")
    monkeypatch.setenv("BACKOFFICE_EMAIL", "seed-admin@example.com")
    monkeypatch.setenv("BACKOFFICE_PASSWORD", "SeedPassword123")

    db = SessionLocal()
    with db:
        assert db.query(User).filter(User.login == "seed-admin").first() is None

    seed_admin()
    seed_admin()

    db = SessionLocal()
    with db:
        admins = db.query(User).filter(User.login == "seed-admin").all()
        assert len(admins) == 1
        assert admins[0].perfil.value == "BACKOFFICE"
        assert admins[0].email == "seed-admin@example.com"


def test_database_enforces_foreign_key_constraints():
    with SessionLocal() as db:
        db.add(Book(nome="Livro", descricao="Descricao", id_usuario=-1))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_app_lifespan_creates_tables_and_seeds_admin():
    Base.metadata.drop_all(bind=engine)
    with engine.begin() as connection:
        connection.exec_driver_sql("DROP TABLE IF EXISTS schema_migrations")

    with TestClient(app) as lifespan_client:
        response = lifespan_client.post(
            "/api/auth/login",
            json={"login": "admin", "senha": "Admin123!"},
        )

    assert response.status_code == 200
    assert response.json()["access_token"]
    with engine.connect() as connection:
        applied_migrations = set(
            connection.execute(
                text("SELECT version FROM schema_migrations")
            ).scalars()
        )
    assert applied_migrations == {
        "001_create_perfil_usuario.sql",
        "002_create_usuario.sql",
        "003_create_livro.sql",
        "004_create_favorito.sql",
        "005_create_imagem_livro.sql",
        "__legacy_schema_compatibility__",
    }


def test_app_lifespan_baselines_existing_schema():
    with engine.begin() as connection:
        connection.exec_driver_sql("DROP TABLE IF EXISTS schema_migrations")

    with TestClient(app) as lifespan_client:
        response = lifespan_client.post(
            "/api/auth/login",
            json={"login": "admin", "senha": "Admin123!"},
        )

    assert response.status_code == 200
    with engine.connect() as connection:
        applied_migrations = set(
            connection.execute(
                text("SELECT version FROM schema_migrations")
            ).scalars()
        )
    assert applied_migrations == {
        "001_create_perfil_usuario.sql",
        "002_create_usuario.sql",
        "003_create_livro.sql",
        "004_create_favorito.sql",
        "005_create_imagem_livro.sql",
        "__legacy_schema_compatibility__",
    }


def test_public_books_filter_hide_unavailable_and_require_three_images():
    db = SessionLocal()
    backoffice_token = login("admin", "Admin123!")
    writer_payload = {
        "nome": "Escritora",
        "email": "escritora@example.com",
        "login": "escritora",
        "senha": "Senha123",
    }
    writer_response = client.post("/api/backoffice/escritores", json=writer_payload, headers=auth(backoffice_token))
    assert writer_response.status_code == 201

    invalid = {"nome": "Incompleto", "descricao": "Descricao", "imagens": [{"caminho": "1.jpg", "ordem": 1}]}
    writer_token = login("escritora", "Senha123")
    assert client.post("/api/books", json=invalid, headers=auth(writer_token)).status_code == 422
    invalid_paths = {
        "nome": "Imagem inexistente",
        "descricao": "Descricao",
        "imagens": [
            {"caminho": f"/media/missing-{index}.png", "ordem": index}
            for index in range(1, 4)
        ],
    }
    assert client.post("/api/books", json=invalid_paths, headers=auth(writer_token)).status_code == 422

    image_records = upload_book_images(writer_token)
    valid = {
        "nome": "Dom Casmurro",
        "descricao": "Um romance",
        "disponivel": True,
        "imagens": image_records,
    }
    created = client.post("/api/books", json=valid, headers=auth(writer_token))
    assert created.status_code == 201
    assert [
        {"caminho": image["caminho"], "ordem": image["ordem"]}
        for image in created.json()["imagens"]
    ] == image_records
    invalid_update = client.patch(
        f"/api/books/{created.json()['id_livro']}",
        json={"imagens": [{"caminho": "replacement.jpg", "ordem": 1}]},
        headers=auth(writer_token),
    )
    assert invalid_update.status_code == 422
    invalid_image_update = client.patch(
        f"/api/books/{created.json()['id_livro']}",
        json={
            "imagens": [
                {"caminho": f"/media/missing-{index}.png", "ordem": index}
                for index in range(1, 4)
            ],
        },
        headers=auth(writer_token),
    )
    assert invalid_image_update.status_code == 422
    second_book = {
        "Nome": "Aventuras",
        "Descricao": "Outra aventura",
        "Disponivel": True,
        "Imagens": [
            {"Caminho": image["caminho"], "Ordem": image["ordem"]}
            for image in image_records
        ],
    }
    second_book_response = client.post(
        "/api/books",
        json=second_book,
        headers=auth(writer_token),
    )
    assert second_book_response.status_code == 201
    assert second_book_response.json()["nome"] == "Aventuras"
    assert client.get("/api/books", params={"nome": "Casmurro"}).status_code == 200
    assert client.get("/api/books/autocomplete", params={"q": "Dom"}).status_code == 200
    book_list = client.get("/api/books").json()
    assert [book["nome"] for book in book_list["items"]] == ["Aventuras", "Dom Casmurro"]
    assert book_list["total"] == 2
    db.close()


def test_upload_book_images_and_use_them_in_a_book():
    backoffice_token = login("admin", "Admin123!")
    writer_payload = {
        "nome": "Escritor",
        "email": "upload-writer@example.com",
        "login": "upload-writer",
        "senha": "Senha123",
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
        "nome": "Leitor",
        "email": "upload-reader@example.com",
        "login": "upload-reader",
        "senha": "Senha123",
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
    assert [image["ordem"] for image in image_records] == [1, 2, 3]
    assert all(image["caminho"].startswith("/media/") for image in image_records)

    created = client.post(
        "/api/books",
        json={
            "nome": "Livro com imagens",
            "descricao": "Imagens armazenadas no servidor",
            "imagens": image_records,
        },
        headers=auth(writer_token),
    )
    assert created.status_code == 201
    assert [
        {"caminho": image["caminho"], "ordem": image["ordem"]}
        for image in created.json()["imagens"]
    ] == image_records

    expected_content_types = ("image/jpeg", "image/png", "image/webp")
    with TestClient(app) as media_client:
        for image_record, expected_content_type in zip(image_records, expected_content_types):
            image_response = media_client.get(image_record["caminho"])
            assert image_response.status_code == 200
            assert image_response.headers["content-type"] == expected_content_type
            with Image.open(BytesIO(image_response.content)) as saved_image:
                assert saved_image.size == (2, 2)


def test_reader_favorites_and_writer_cannot_edit_other_book():
    from app.core.security import hash_password

    db = SessionLocal()
    writer = User(
        nome="Autor A",
        email="a@example.com",
        login="autor-a",
        senha_hash=hash_password("Senha123"),
        perfil="ESCRITOR",
    )
    reader = User(
        nome="Leitor",
        email="l@example.com",
        login="leitor",
        senha_hash=hash_password("Senha123"),
        perfil="LEITOR",
    )
    other_writer = User(
        nome="Autor B",
        email="b@example.com",
        login="autor-b",
        senha_hash=hash_password("Senha123"),
        perfil="ESCRITOR",
    )
    db.add_all([writer, reader, other_writer])
    db.commit()

    book = Book(nome="Livro", descricao="Descricao", disponivel=True, id_usuario=writer.id_usuario)
    db.add(book)
    db.flush()
    db.add_all([
        BookImage(id_livro=book.id_livro, caminho=f"{i}.jpg", ordem=i)
        for i in range(1, 4)
    ])
    db.commit()
    book_id = book.id_livro
    db.close()

    reader_token = login("leitor", "Senha123")
    assert client.put(f"/api/favorites/{book_id}", headers=auth(reader_token)).status_code == 204
    assert client.put(f"/api/favorites/{book_id}", headers=auth(reader_token)).status_code == 204
    assert len(client.get("/api/favorites", headers=auth(reader_token)).json()) == 1
    assert client.delete(f"/api/favorites/{book_id}", headers=auth(reader_token)).status_code == 204

    other_token = login("autor-b", "Senha123")
    assert client.patch(
        f"/api/books/{book_id}",
        json={"nome": "Outro"},
        headers=auth(other_token),
    ).status_code == 403