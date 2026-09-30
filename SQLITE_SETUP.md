# SQLite setup

WorkBloom uses the local file `data/workbloom.sqlite3`. SQLite comes with Python, and the backend creates missing tables automatically. No MySQL service, database username, password, or `.env` configuration is needed.

## Start the application

From the project folder, start the backend:

```powershell
.\.venv\Scripts\python.exe -B api.py
```

In another terminal, start the frontend:

```powershell
cd frontend
npm run dev
```

Open http://localhost:5173. If the backend was already running, stop it with Ctrl+C and start it again to load the updated SQLite code.

## Where accounts and results are saved

```text
React website -> FastAPI (api.py) -> database.py -> data/workbloom.sqlite3
```

- `users` stores registered accounts, including name, email and password hash.
- `assessments` stores each prediction, its six inputs, model version and recommendations.
- `sessions` stores hashed session tokens used to keep users signed in.
- Each assessment's `user_id` refers to the account's `users.id`.

Existing records in this SQLite file are retained. The old profile and weekly-entry tables also remain compatible. Passwords are hashed rather than stored as readable text.

`sqlite_schema.sql` contains the table definitions. `database.py` opens a connection, enables foreign keys, commits successful writes and rolls back failed writes. `api.py` uses parameterized SQLite queries. No MySQL driver is used by the application.

## View registered accounts

Run this from the project folder to display account IDs, names, emails and creation dates:

```powershell
@'
import database
with database.connection() as db:
    for row in db.execute("SELECT id, name, email, created_at FROM users ORDER BY id DESC"):
        print(dict(row))
'@ | .\.venv\Scripts\python.exe -B -
```

To see saved predictions through the website, sign in and open **Previous results** below the prediction form. A SQLite database viewer can also open the database file and browse `users` and `assessments`.

The database is a binary file, so opening it as ordinary text in the IDE will not display the records correctly. The `workbloom.sqlite3-wal` and `workbloom.sqlite3-shm` files are SQLite working files that may appear while the database is in use; they are not separate databases.

## Back up the database

Use a new filename each time:

```powershell
.\.venv\Scripts\python.exe -B database.py backup backups/workbloom.sqlite3
```

This creates a consistent, restorable SQLite copy, including committed changes still in the write-ahead log. To restore, stop every app/viewer using the database and choose the backup through the `WORKBLOOM_DB` environment variable before starting the backend:

```powershell
$env:WORKBLOOM_DB = (Resolve-Path backups/workbloom.sqlite3).Path
.\.venv\Scripts\python.exe -B api.py
```

That selected file becomes the active writable database. Keep a separate copy of the backup if you need to retain the original snapshot. Remove the override to return to `data/workbloom.sqlite3`:

```powershell
Remove-Item Env:WORKBLOOM_DB -ErrorAction SilentlyContinue
```

## Checks

```powershell
.\.venv\Scripts\python.exe -B -m unittest test_api test_predict test_concurrency
cd frontend
npm run build
npm test
```

Tests use separate database files under `data/tests`, so they do not add or remove your real accounts.
