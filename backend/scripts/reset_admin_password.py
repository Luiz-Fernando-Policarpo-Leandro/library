"""Redefine a senha do BackOffice e invalida as sessões existentes.

Uso (a partir da pasta ``backend``)::

    python scripts/reset_admin_password.py

O script carrega o arquivo ``.env`` (ou as variáveis já exportadas no
ambiente), pede a nova senha de forma interativa e valida a política de senha
antes de aplicá-la.
"""

import getpass
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))


def _load_dotenv() -> None:
    env_path = BACKEND_DIR / ".env"
    if not env_path.is_file():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def _prompt_password() -> str:
    while True:
        password = getpass.getpass("Nova senha do BackOffice: ")
        confirmation = getpass.getpass("Confirme a nova senha: ")
        if password != confirmation:
            print("As senhas não conferem. Tente novamente.\n")
            continue
        return password


def main() -> int:
    _load_dotenv()

    from app.core.password_policy import validate_password_strength
    from app.core.security import hash_password
    from app.database.base import SessionLocal
    from app.models.user import User, UserRole

    login = os.getenv("BACKOFFICE_LOGIN", "admin")

    with SessionLocal() as db:
        admin = db.query(User).filter(User.login == login).one_or_none()
        if admin is None:
            print(f"Usuário '{login}' não encontrado.")
            return 1
        if admin.perfil != UserRole.BACKOFFICE:
            print(f"O usuário '{login}' não possui perfil de BackOffice.")
            return 1

    password = _prompt_password()
    error = validate_password_strength(password)
    if error:
        print(f"Senha recusada: {error}")
        return 1

    with SessionLocal() as db:
        admin = db.query(User).filter(User.login == login).one()
        admin.senha_hash = hash_password(password)
        admin.credencial_versao += 1
        admin.ativo = True
        db.commit()

    print(f"Senha do BackOffice '{login}' atualizada. Sessões anteriores foram invalidadas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
