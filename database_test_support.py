"""Keep automated tests separate from the user's SQLite database."""
import os
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4


@contextmanager
def temporary_database():
    directory = Path(__file__).resolve().parent / "data" / "tests"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / ("unit-" + uuid4().hex + ".sqlite3")
    with path.open("xb"):
        pass
    try:
        with patch.dict(os.environ, {"WORKBLOOM_DB": str(path)}):
            yield path
    finally:
        for suffix in ("-wal", "-shm", ""):
            Path(str(path) + suffix).unlink(missing_ok=True)
