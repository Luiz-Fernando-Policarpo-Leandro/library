import os
from tempfile import TemporaryDirectory


_test_database_directory = TemporaryDirectory(prefix="library-tests-")
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL",
    f"sqlite:///{_test_database_directory.name}/tests.sqlite3",
)
os.environ["UPLOAD_DIR"] = os.getenv(
    "TEST_UPLOAD_DIR",
    f"{_test_database_directory.name}/uploads",
)
