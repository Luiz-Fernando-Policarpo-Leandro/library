"""Testes das proteções de segurança da API."""

import pytest
from fastapi.testclient import TestClient

from app.core.rate_limit import LOGIN_ACCOUNT_LIMIT, LOGIN_IP_LIMIT, REGISTER_LIMIT
from app.core.security import hash_password
from app.database.base import Base, engine, SessionLocal
from app.database.seed import seed_admin
from app.main import app
from app.models.user import User


client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_state():
    LOGIN_ACCOUNT_LIMIT.clear()
    LOGIN_IP_LIMIT.clear()
    REGISTER_LIMIT.clear()
    client.cookies.clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_admin()
    yield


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


def register_reader(login_name: str = "leitor") -> dict:
    response = client.post(
        "/api/auth/register",
        json={
            "nome": "Leitor",
            "email": f"{login_name}@example.com",
            "login": login_name,
            "senha": "SenhaForte123",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_login_blocks_after_repeated_failures():
    for _ in range(5):
        response = client.post(
            "/api/auth/login",
            json={"login": "admin", "senha": "senha-errada"},
        )
        assert response.status_code == 401

    blocked = client.post(
        "/api/auth/login",
        json={"login": "admin", "senha": "senha-errada"},
    )
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_login_releases_the_block_after_a_successful_login():
    for _ in range(3):
        client.post("/api/auth/login", json={"login": "admin", "senha": "senha-errada"})

    assert login("admin", "Admin123!") is not None
    assert client.post(
        "/api/auth/login",
        json={"login": "admin", "senha": "senha-errada"},
    ).status_code == 401


def test_public_profile_does_not_expose_login():
    reader = register_reader()
    profile = client.get(f"/api/users/{reader['id_usuario']}")
    assert profile.status_code == 200
    assert "login" not in profile.json()
    assert "email" not in profile.json()
    assert "ativo" not in profile.json()


def test_owner_and_backoffice_see_the_login():
    reader = register_reader()
    reader_token = login("leitor", "SenhaForte123")
    owner_profile = client.get(
        f"/api/users/{reader['id_usuario']}",
        headers=auth(reader_token),
    )
    assert owner_profile.json()["login"] == "leitor"

    backoffice_profile = client.get(
        f"/api/users/{reader['id_usuario']}",
        headers=auth(login("admin", "Admin123!")),
    )
    assert backoffice_profile.json()["login"] == "leitor"


def test_weak_passwords_are_rejected():
    response = client.post(
        "/api/auth/register",
        json={
            "nome": "Fraco",
            "email": "fraco@example.com",
            "login": "fraco",
            "senha": "senha123",
        },
    )
    assert response.status_code == 422


def test_password_change_invalidates_previous_sessions():
    reader = register_reader()
    old_token = login("leitor", "SenhaForte123")

    changed = client.patch(
        "/api/auth/password",
        json={"senha_atual": "SenhaForte123", "nova_senha": "OutraSenha456"},
        headers=auth(old_token),
    )
    assert changed.status_code == 204

    # O token antigo deixa de funcionar.
    assert client.get("/api/auth/me", headers=auth(old_token)).status_code == 401

    # A nova senha funciona e a antiga não.
    assert login("leitor", "OutraSenha456") is not None
    assert client.post(
        "/api/auth/login",
        json={"login": "leitor", "senha": "SenhaForte123"},
    ).status_code == 401


def test_password_change_requires_the_current_password():
    reader = register_reader()
    token = login("leitor", "SenhaForte123")
    response = client.patch(
        "/api/auth/password",
        json={"senha_atual": "senha-errada", "nova_senha": "OutraSenha456"},
        headers=auth(token),
    )
    assert response.status_code == 400


def test_password_change_requires_authentication():
    response = client.patch(
        "/api/auth/password",
        json={"senha_atual": "SenhaForte123", "nova_senha": "OutraSenha456"},
    )
    assert response.status_code == 401


def test_backoffice_can_reset_password_and_old_session_stops_working():
    reader = register_reader()
    reader_token = login("leitor", "SenhaForte123")
    backoffice_token = login("admin", "Admin123!")

    reset = client.patch(
        f"/api/backoffice/usuarios/{reader['id_usuario']}/senha",
        json={"nova_senha": "SenhaResetada789"},
        headers=auth(backoffice_token),
    )
    assert reset.status_code == 200
    assert client.get("/api/auth/me", headers=auth(reader_token)).status_code == 401
    assert login("leitor", "SenhaResetada789") is not None


def test_deactivation_blocks_access_and_invalidates_sessions():
    reader = register_reader()
    reader_token = login("leitor", "SenhaForte123")
    backoffice_token = login("admin", "Admin123!")

    response = client.patch(
        f"/api/backoffice/usuarios/{reader['id_usuario']}/situacao",
        json={"ativo": False},
        headers=auth(backoffice_token),
    )
    assert response.status_code == 200
    assert response.json()["ativo"] is False
    assert client.get("/api/auth/me", headers=auth(reader_token)).status_code == 401
    assert client.post(
        "/api/auth/login",
        json={"login": "leitor", "senha": "SenhaForte123"},
    ).status_code == 401


def test_backoffice_cannot_deactivate_itself():
    backoffice_token = login("admin", "Admin123!")
    admin_id = client.get("/api/auth/me", headers=auth(backoffice_token)).json()["id_usuario"]
    response = client.patch(
        f"/api/backoffice/usuarios/{admin_id}/situacao",
        json={"ativo": False},
        headers=auth(backoffice_token),
    )
    assert response.status_code == 409


def test_reader_cannot_change_situation_of_other_accounts():
    reader = register_reader()
    other = register_reader("outro")
    reader_token = login("leitor", "SenhaForte123")
    response = client.patch(
        f"/api/backoffice/usuarios/{other['id_usuario']}/situacao",
        json={"ativo": False},
        headers=auth(reader_token),
    )
    assert response.status_code == 403


def test_security_headers_are_present():
    response = client.get("/api/books")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "referrer-policy" in response.headers
    assert "content-security-policy" in response.headers


def test_auth_responses_are_not_cached():
    response = client.post(
        "/api/auth/login",
        json={"login": "admin", "senha": "Admin123!"},
    )
    assert response.headers["cache-control"] == "no-store"


def test_cookie_authenticated_mutations_still_require_allowed_origin():
    reader = register_reader()
    token = login("leitor", "SenhaForte123")
    response = client.put(
        "/api/favorites/1",
        headers={"Cookie": f"access_token={token}"},
    )
    assert response.status_code == 403


def test_inactive_user_cannot_use_a_previously_issued_token():
    reader = register_reader()
    token = login("leitor", "SenhaForte123")
    with SessionLocal() as db:
        user = db.query(User).filter(User.login == "leitor").one()
        user.ativo = False
        db.commit()
    assert client.get("/api/auth/me", headers=auth(token)).status_code == 401


def test_token_signed_with_another_secret_is_rejected():
    import jwt

    forged = jwt.encode(
        {"sub": "1", "ver": 1, "iss": "entrelinhas-api", "aud": "entrelinhas-web", "exp": 9999999999},
        "chave-invasora-com-32-bytes-exatamente",
        algorithm="HS256",
    )
    assert client.get("/api/auth/me", headers=auth(forged)).status_code == 401


def test_password_hash_never_leaves_the_api():
    response = client.post(
        "/api/auth/register",
        json={
            "nome": "Leitor",
            "email": "hash@example.com",
            "login": "hash",
            "senha": "SenhaForte123",
        },
    )
    assert "senha_hash" not in response.json()
    assert "SenhaHash" not in response.json()
    assert hash_password("SenhaForte123") not in response.text
