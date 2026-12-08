from io import BytesIO
from datetime import datetime, timedelta, timezone

import pytest
import jwt
from sqlalchemy import text
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.exc import IntegrityError

from app.core.security import AUTH_COOKIE_SECURE, AUTH_COOKIE_SAMESITE, SECRET_KEY, hash_password
from app.database.base import Base, engine, SessionLocal
from app.database.seed import seed_admin
from app.main import app
from app.models.book import Book, BookImage
from app.models.user import User


client = TestClient(app)


def setup_function():
    client.cookies.clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_admin()


def login(login: str, password: str) -> str:
    response = client.post("/api/auth/login", json={"login": login, "senha": password})
    assert response.status_code == 200
    token = response.cookies["access_token"]
    client.cookies.clear()
    return token


def auth(token: str) -> dict[str, str]:
    return {
        "Cookie": f"access_token={token}",
        "Origin": "http://localhost:4200",
    }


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
    assert "access_token" not in login_response.json()
    assert login_response.headers["set-cookie"].startswith("access_token=")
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


def test_cookie_session_me_and_logout():
    client.post(
        "/api/auth/register",
        json={
            "nome": "Sessao",
            "email": "sessao@example.com",
            "login": "sessao",
            "senha": "Senha123",
        },
    )
    login_response = client.post(
        "/api/auth/login",
        json={"login": "sessao", "senha": "Senha123"},
    )
    cookie = login_response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "max-age=28800" in cookie
    assert "path=/api" in cookie
    assert f"samesite={AUTH_COOKIE_SAMESITE}" in cookie
    assert ("; secure" in cookie) is AUTH_COOKIE_SECURE
    assert login_response.json() == {
        "id_usuario": login_response.json()["id_usuario"],
        "nome": "Sessao",
        "email": "sessao@example.com",
        "login": "sessao",
        "perfil": "LEITOR",
        "ativo": True,
    }

    session_cookie = login_response.cookies["access_token"]
    me_response = client.get("/api/auth/me", headers={"Cookie": f"access_token={session_cookie}"})
    assert me_response.status_code == 200
    assert me_response.json()["login"] == "sessao"
    client.cookies.clear()
    assert client.get("/api/auth/me").status_code == 401

    logout_response = client.post(
        "/api/auth/logout",
        headers=auth(session_cookie),
    )
    assert logout_response.status_code == 204
    assert "max-age=0" in logout_response.headers["set-cookie"].lower()
    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_invalid_and_expired_tokens():
    expired = jwt.encode(
        {
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
        },
        SECRET_KEY,
        algorithm="HS256",
    )
    assert client.get(
        "/api/auth/me",
        headers={"Cookie": "access_token=invalid"},
    ).status_code == 401
    assert client.get(
        "/api/auth/me",
        headers={"Cookie": f"access_token={expired}"},
    ).status_code == 401


def test_cookie_authenticated_mutations_require_allowed_origin():
    client.post(
        "/api/auth/register",
        json={
            "nome": "CSRF",
            "email": "csrf@example.com",
            "login": "csrf",
            "senha": "Senha123",
        },
    )
    token = login("csrf", "Senha123")
    response = client.put(
        "/api/favorites/1",
        headers={"Cookie": f"access_token={token}"},
    )
    assert response.status_code == 403
    assert client.put(
        "/api/favorites/1",
        headers={
            "Cookie": f"access_token={token}",
            "Origin": "https://attacker.example",
        },
    ).status_code == 403
    assert client.put("/api/favorites/1", headers=auth(token)).status_code != 403


def test_cors_allows_configured_origin_with_credentials():
    response = client.options(
        "/api/auth/login",
        headers={
            "Origin": "http://localhost:4200",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:4200"
    assert response.headers["access-control-allow-credentials"] == "true"


def test_inactive_users_cannot_login_or_use_me():
    with SessionLocal() as db:
        db.add(
            User(
                nome="Inativo",
                email="inativo@example.com",
                login="inativo",
                senha_hash=hash_password("Senha123"),
                ativo=True,
            )
        )
        db.commit()
    session_token = login("inativo", "Senha123")
    with SessionLocal() as db:
        user = db.query(User).filter(User.login == "inativo").one()
        user.ativo = False
        db.commit()
    assert client.post(
        "/api/auth/login",
        json={"login": "inativo", "senha": "Senha123"},
    ).status_code == 401
    assert client.get(
        "/api/auth/me",
        headers={"Cookie": f"access_token={session_token}"},
    ).status_code == 401


def test_invalid_login_does_not_set_auth_cookie():
    response = client.post(
        "/api/auth/login",
        json={"login": "missing", "senha": "incorrect"},
    )
    assert response.status_code == 401
    assert "set-cookie" not in response.headers


def test_backoffice_can_list_users_and_promote_readers():
    reader = client.post(
        "/api/auth/register",
        json={
            "nome": "Promovida",
            "email": "promovida@example.com",
            "login": "promovida",
            "senha": "Senha123",
        },
    ).json()
    backoffice_token = login("admin", "Admin123!")
    reader_headers = auth(login("promovida", "Senha123"))

    users_response = client.get(
        "/api/backoffice/usuarios",
        params={"perfil": "LEITOR"},
        headers=auth(backoffice_token),
    )
    assert users_response.status_code == 200
    assert [user["login"] for user in users_response.json()] == ["promovida"]
    assert "senha_hash" not in users_response.json()[0]
    assert client.get("/api/backoffice/usuarios", headers=reader_headers).status_code == 403

    promoted = client.post(
        f"/api/backoffice/usuarios/{reader['id_usuario']}/promover",
        headers=auth(backoffice_token),
    )
    assert promoted.status_code == 200
    assert promoted.json()["perfil"] == "ESCRITOR"
    assert client.post(
        f"/api/backoffice/usuarios/{reader['id_usuario']}/promover",
        headers=auth(backoffice_token),
    ).status_code == 409
    assert client.post(
        "/api/backoffice/usuarios/999999/promover",
        headers=auth(backoffice_token),
    ).status_code == 404


def test_unpublishing_clears_favorites_and_enforces_visibility_by_role():
    backoffice_token = login("admin", "Admin123!")
    writer_response = client.post(
        "/api/backoffice/escritores",
        json={
            "nome": "Autora",
            "email": "autora@example.com",
            "login": "autora",
            "senha": "Senha123",
        },
        headers=auth(backoffice_token),
    )
    writer_id = writer_response.json()["id_usuario"]
    writer_token = login("autora", "Senha123")
    images = upload_book_images(writer_token)

    created = client.post(
        "/api/books",
        json={
            "nome": "Livro visível",
            "descricao": "Descrição",
            "imagens": images,
        },
        headers=auth(writer_token),
    )
    assert created.status_code == 201
    book_id = created.json()["id_livro"]

    other_writer_response = client.post(
        "/api/backoffice/escritores",
        json={
            "nome": "Outro autor",
            "email": "outro@example.com",
            "login": "outro",
            "senha": "Senha123",
        },
        headers=auth(backoffice_token),
    )
    assert other_writer_response.status_code == 201
    other_writer_token = login("outro", "Senha123")

    reader_payload = {
        "nome": "Leitora",
        "email": "leitora@example.com",
        "login": "leitora",
        "senha": "Senha123",
    }
    client.post("/api/auth/register", json=reader_payload)
    reader_token = login("leitora", "Senha123")
    reader_headers = auth(reader_token)
    assert client.put(f"/api/favorites/{book_id}", headers=reader_headers).status_code == 204
    assert len(client.get("/api/favorites", headers=reader_headers).json()) == 1

    unpublished = client.patch(
        f"/api/books/{book_id}",
        json={"disponivel": False},
        headers=auth(writer_token),
    )
    assert unpublished.status_code == 200
    assert unpublished.json()["autor"]["id_usuario"] == writer_id
    assert client.get("/api/favorites", headers=reader_headers).json() == []
    assert client.put(f"/api/favorites/{book_id}", headers=reader_headers).status_code == 404
    assert all(
        item["id_livro"] != book_id
        for item in client.get("/api/books").json()["items"]
    )
    assert client.get(f"/api/books/{book_id}").status_code == 404
    assert client.get(f"/api/books/{book_id}", headers=auth(other_writer_token)).status_code == 404
    assert client.get(f"/api/books/{book_id}", headers=auth(writer_token)).status_code == 200
    assert client.get(f"/api/books/{book_id}", headers=auth(backoffice_token)).status_code == 200
    mine = client.get("/api/books/mine", headers=auth(writer_token))
    assert [book["id_livro"] for book in mine.json()] == [book_id]
    assert client.patch(
        f"/api/books/{book_id}",
        json={"disponivel": True},
        headers=auth(other_writer_token),
    ).status_code == 403


def test_writer_cannot_choose_another_owner_when_creating_books():
    backoffice_token = login("admin", "Admin123!")
    writer_response = client.post(
        "/api/backoffice/escritores",
        json={
            "nome": "Escritor A",
            "email": "escritor-a@example.com",
            "login": "escritor-a",
            "senha": "Senha123",
        },
        headers=auth(backoffice_token),
    )
    other_response = client.post(
        "/api/backoffice/escritores",
        json={
            "nome": "Escritor B",
            "email": "escritor-b@example.com",
            "login": "escritor-b",
            "senha": "Senha123",
        },
        headers=auth(backoffice_token),
    )
    writer_token = login("escritor-a", "Senha123")
    images = upload_book_images(writer_token)
    response = client.post(
        "/api/books",
        json={
            "nome": "Publicação",
            "descricao": "Descrição",
            "imagens": images,
            "id_usuario": other_response.json()["id_usuario"],
        },
        headers=auth(writer_token),
    )
    assert response.status_code == 403
    assert writer_response.json()["id_usuario"] != other_response.json()["id_usuario"]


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
    assert "access_token" not in response.json()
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

    one_image_upload = client.post(
        "/api/books/images",
        files=[files[0]],
        headers=auth(writer_token),
    )
    assert one_image_upload.status_code == 201
    assert len(one_image_upload.json()) == 1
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