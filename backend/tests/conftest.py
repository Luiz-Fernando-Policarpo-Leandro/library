import os
from tempfile import TemporaryDirectory

from sqlalchemy.engine import make_url


test_database_url = os.getenv("TEST_DATABASE_URL")
if not test_database_url:
    raise RuntimeError("Defina TEST_DATABASE_URL para executar testes no PostgreSQL.")

parsed_test_database_url = make_url(test_database_url)
if parsed_test_database_url.get_backend_name() != "postgresql":
    raise RuntimeError("TEST_DATABASE_URL deve apontar para PostgreSQL.")
if parsed_test_database_url.database != "library_test":
    raise RuntimeError("Os testes só podem executar no banco PostgreSQL 'library_test'.")

os.environ["DATABASE_URL"] = test_database_url
if "TEST_UPLOAD_DIR" in os.environ:
    os.environ["UPLOAD_DIR"] = os.environ["TEST_UPLOAD_DIR"]
else:
    _test_upload_directory = TemporaryDirectory(prefix="library-test-uploads-")
    os.environ["UPLOAD_DIR"] = _test_upload_directory.name
