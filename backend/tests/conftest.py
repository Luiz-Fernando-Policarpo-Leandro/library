import os
from tempfile import TemporaryDirectory

from sqlalchemy.engine import make_url


os.environ.update(
    {
        "SECRET_KEY": "test-secret-key-that-is-not-for-real-usage",
        "PASSWORD_PEPPER": "test-password-pepper-that-is-not-for-real-usage",
        "ENVIRONMENT": "development",
        "AUTH_COOKIE_SECURE": "false",
        "AUTH_COOKIE_SAMESITE": "lax",
        "AUTH_ALLOWED_ORIGINS": "http://localhost:4200",
        "BACKOFFICE_LOGIN": "admin",
        "BACKOFFICE_EMAIL": "admin@livros.local",
        "BACKOFFICE_PASSWORD": "Admin123!",
    }
)

test_database_url = os.getenv("TEST_DATABASE_URL", "sqlite://")

parsed_test_database_url = make_url(test_database_url)
if parsed_test_database_url.get_backend_name() == "sqlite":
    if parsed_test_database_url.database not in (None, "", ":memory:"):
        raise RuntimeError("TEST_DATABASE_URL SQLite deve usar um banco em memória.")
elif parsed_test_database_url.get_backend_name() == "postgresql":
    if parsed_test_database_url.database != "library_test":
        raise RuntimeError("Os testes PostgreSQL só podem usar o banco 'library_test'.")
else:
    raise RuntimeError("TEST_DATABASE_URL deve apontar para SQLite ou PostgreSQL.")

os.environ["DATABASE_URL"] = test_database_url
if "TEST_UPLOAD_DIR" in os.environ:
    os.environ["UPLOAD_DIR"] = os.environ["TEST_UPLOAD_DIR"]
else:
    _test_upload_directory = TemporaryDirectory(prefix="library-test-uploads-")
    os.environ["UPLOAD_DIR"] = _test_upload_directory.name
