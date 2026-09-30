CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    gender TEXT NOT NULL CHECK(gender IN ('Female','Male')),
    company_type TEXT NOT NULL CHECK(company_type IN ('Product','Service')),
    wfh_setup TEXT NOT NULL CHECK(wfh_setup IN ('Yes','No')),
    designation INTEGER NOT NULL CHECK(designation BETWEEN 0 AND 5)
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    week TEXT NOT NULL,
    resource_allocation INTEGER NOT NULL CHECK(resource_allocation BETWEEN 1 AND 10),
    mental_fatigue REAL NOT NULL CHECK(mental_fatigue BETWEEN 0 AND 10),
    notes TEXT NOT NULL DEFAULT '', prediction REAL NOT NULL,
    model_name TEXT NOT NULL, model_version TEXT NOT NULL, inputs_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, week)
);
CREATE TABLE IF NOT EXISTS prediction_history (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES entries(id) ON DELETE CASCADE,
    prediction REAL NOT NULL, model_name TEXT NOT NULL,
    model_version TEXT NOT NULL, inputs_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS manager_invites (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS login_attempts (
    key TEXT PRIMARY KEY, count INTEGER NOT NULL, reset_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS assessments (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    inputs_json TEXT NOT NULL, prediction REAL NOT NULL,
    model_name TEXT NOT NULL, model_version TEXT NOT NULL,
    recommendations_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_invites_user ON manager_invites(user_id);
CREATE INDEX IF NOT EXISTS idx_assessments_user ON assessments(user_id);
