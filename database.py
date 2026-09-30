import os
import sqlite3
from contextlib import contextmanager, closing
from pathlib import Path
from sqlite3 import IntegrityError

PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_PATH = PROJECT_DIR / "data" / "workbloom.sqlite3"
SCHEMA_VERSION = 2


def database_path():
    """The default database lives beside the code, regardless of working directory."""
    return Path(os.environ.get("WORKBLOOM_DB", DEFAULT_PATH)).resolve()


@contextmanager
def connection():
    """Commit successful writes together, or roll them back on failure."""
    db = sqlite3.connect(database_path(), timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize():
   
    database_path().parent.mkdir(parents=True, exist_ok=True)
    with connection() as db:
        db.execute("PRAGMA journal_mode = WAL")
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise RuntimeError("This database was created by a newer WorkBloom version.")
        for statement in (PROJECT_DIR / "sqlite_schema.sql").read_text(encoding="utf-8").split(";"):
            if statement.strip():
                db.execute(statement)
        db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def backup(destination):
    """Make a restorable SQLite backup, including committed WAL transactions."""
    destination = Path(destination).resolve()
    if destination == database_path():
        raise ValueError("Choose a different backup path.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents overwriting an existing backup.
    with destination.open("xb"):
        pass
    try:
        with connection() as source:
            with closing(sqlite3.connect(destination)) as target:
                source.backup(target)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return destination


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Initialize or back up the local SQLite database.")
    parser.add_argument("command", choices=["init", "backup"], nargs="?", default="init")
    parser.add_argument("destination", nargs="?")
    args = parser.parse_args()
    if args.command == "init":
        initialize()
        print(f"SQLite ready: {database_path()}")
    elif not args.destination:
        parser.error("backup requires a new destination filename")
    else:
        print(backup(args.destination))
