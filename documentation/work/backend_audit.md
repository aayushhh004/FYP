# Backend and database audit for WorkBloom report

Audit date: 30 September 2026. Source review only; no application code or real account records were changed or inspected. Automated tests use temporary databases. No AGENTS.md was returned by the workspace file search.

## Current implemented scope

WorkBloom is a local React/FastAPI application backed by SQLite, not MySQL. The active interface signs a user in, accepts all six model inputs in one assessment, persists each submission as a new assessment, displays the score and rule-based recommendations, and lists/opens/deletes the user's saved results. It does not require a separately saved work profile. `frontend/src/App.jsx` imports Auth, Assessment, Results and History and uses `/api/assessments`.

The older profile/weekly-entry/manager-invite API remains implemented but is not exposed in the active frontend. Do not present a manager dashboard, weekly planner, profile setup, admin dashboard, team analytics, password reset, email verification, or clinical diagnosis as part of the current delivered interface. Historical `.pkl` models and preprocessing scripts are not the active prediction path.

## Backend architecture

`api.py` defines FastAPI application startup, request validation, authentication, API routes, prediction calls and persistence. Startup calls `database.initialize()`. `security.py` implements password/session helpers. `database.py` opens SQLite transactions and creates/backups the schema. `predict.py` loads the versioned active scikit-learn pipeline; `recommendations.py` applies deterministic score bands. Uvicorn binds `127.0.0.1:8000` when running `api.py` directly.

Assessment sequence: browser submits six inputs with cookie -> authenticated dependency identifies user from hashed session -> Pydantic validates body -> `predict_details` returns score and model identity -> `recommendations_for` generates advice -> one database transaction inserts inputs JSON, score, model identity and advice JSON -> API returns saved record with generated id and timestamp. Failure during prediction returns 503 before an assessment is inserted. A model evaluation does not retrain the model. Listing and deletion restrict SQL to current user's id.

## API inventory (18 explicitly declared routes)

| Method and path | Access | Behavior |
|---|---|---|
| GET `/api/health` | Public | Executes `SELECT 1`, returns status ok; does not test the model. |
| POST `/api/auth/register` | Public | Creates user and session, 201; duplicate email 409. |
| POST `/api/auth/login` | Public | Validates credentials, rate limits and starts session, 200; invalid 401; throttled 429. |
| GET `/api/auth/me` | Session | Returns public id/name/email. |
| POST `/api/auth/logout` | Cookie if present | Deletes matching session and clears cookie; idempotent response `{ok:true}`. |
| POST `/api/assessments` | Session | Validates six fields, predicts, generates recommendations, inserts one new assessment; 201. |
| GET `/api/assessments` | Session | Lists own assessments ordered by descending id. |
| DELETE `/api/assessments/{assessment_id}` | Session | Deletes only the owned assessment; nonexistent or another user's id returns 404. |
| GET `/api/model` | Session | Reports model version/name, selection metric, held-out test and limitations; 503 if expected model loading errors occur. Not used by active UI. |
| GET `/api/profile` | Session | Returns saved legacy profile or null. |
| PUT `/api/profile` | Session | Inserts/updates four legacy profile inputs. |
| POST `/api/predictions` | Session + profile | Predicts from saved profile plus two numerical inputs without saving a result. |
| GET `/api/entries` | Session | Lists legacy weekly entries for current user, newest week first. |
| GET `/api/entries/{entry_id}` | Session | Retrieves only an owned legacy weekly entry; otherwise 404. |
| POST `/api/entries` | Session + profile | Upserts one entry per user/week and adds immutable prediction-history snapshot. |
| POST `/api/manager-invites` | Session | Replaces user's prior invite with a fresh seven-day token. |
| DELETE `/api/manager-invites` | Session | Revokes all current user's invite tokens. |
| GET `/api/manager-invites/{token}` | Valid unexpired invite token | Returns name and allowed weekly score summary; hides email, notes and demographic/profile values. Not an authenticated manager role. |

FastAPI additionally supplies its framework-generated OpenAPI/documentation routes by default.

## Request fields and validation

All declared request models forbid extra keys. Registration name is trimmed and 2-80 characters. Email is trimmed/lowercased, maximum 254 characters, and validated using a simple email-pattern regular expression (not deliverability verification). Password is 8-128 characters. Login accepts the same email/password constraints.

| Model field | API constraint | Dataset/report interpretation |
|---|---|---|
| gender | `Female` or `Male` | Categories inherited from source dataset; not comprehensive gender representation. |
| company_type | `Product` or `Service` | Company classification. |
| wfh_setup | `Yes` or `No` | Availability of work-from-home setup. |
| designation | Strict integer 0-5 | Dataset organizational-level code; no documented job-title mapping. |
| resource_allocation | Strict integer 1-10 | Dataset input scale; do not invent weekly/daily conversion. |
| mental_fatigue | Finite numerical value 0-10 | User-entered dataset-scale fatigue score. |

Legacy entry additionally accepts a Monday date in current/past weeks and notes up to 1,000 characters. Missing date defaults to current week's Monday. Malformed bodies return 422. Client-supplied user id, prediction or model identity cannot override server values.

## Physical data dictionary

SQLite schema version 2 is stored in `PRAGMA user_version`. All declared columns below are NOT NULL except SQLite INTEGER PRIMARY KEY semantics. All user/entry foreign keys specify ON DELETE CASCADE. Dates are SQLite CURRENT_TIMESTAMP text values; expiration/reset values are integer epoch seconds. Main database is `data/workbloom.sqlite3`, anchored to the project directory; `WORKBLOOM_DB` optionally selects another file.

| Table | Columns | Relationships and constraints |
|---|---|---|
| users | id INTEGER PK; name TEXT; email TEXT; password_hash TEXT; created_at TEXT DEFAULT CURRENT_TIMESTAMP | Email UNIQUE COLLATE NOCASE. |
| assessments | id INTEGER PK; user_id INTEGER FK; inputs_json TEXT; prediction REAL; model_name TEXT; model_version TEXT; recommendations_json TEXT; created_at TEXT DEFAULT CURRENT_TIMESTAMP | Many assessments per user; user_id -> users.id; explicit user-id index. No unique constraint by date, so repeated submissions are separate records. Six inputs and exact advice stored as JSON text snapshots. |
| sessions | token_hash TEXT PK; user_id INTEGER FK; expires_at INTEGER | Many sessions per user; user_id -> users.id; explicit user-id index. |
| login_attempts | key TEXT PK; count INTEGER; reset_at INTEGER | Independent rate-limit bucket keyed by hashed client-host/email pair; no FK. |
| profiles (legacy) | user_id INTEGER PK/FK; gender TEXT; company_type TEXT; wfh_setup TEXT; designation INTEGER | Zero or one profile per user; user_id -> users.id. SQL CHECK constraints on categorical domains and designation 0-5. |
| entries (legacy) | id INTEGER PK; user_id INTEGER FK; week TEXT; resource_allocation INTEGER; mental_fatigue REAL; notes TEXT DEFAULT ''; prediction REAL; model_name TEXT; model_version TEXT; inputs_json TEXT; created_at TEXT DEFAULT CURRENT_TIMESTAMP; updated_at TEXT DEFAULT CURRENT_TIMESTAMP | user_id -> users.id; UNIQUE(user_id,week); allocation CHECK 1-10; fatigue CHECK 0-10. Week updates replace current entry but preserve separate prediction_history records. |
| prediction_history (legacy) | id INTEGER PK; entry_id INTEGER FK; prediction REAL; model_name TEXT; model_version TEXT; inputs_json TEXT; created_at TEXT DEFAULT CURRENT_TIMESTAMP | Many history snapshots per entry; entry_id -> entries.id. |
| manager_invites (legacy) | token_hash TEXT PK; user_id INTEGER FK; expires_at INTEGER | user_id -> users.id; explicit user-id index. At most one current token per user is enforced by application replacement, not a UNIQUE(user_id) constraint. |

ER relationships: users 1--0..many assessments; users 1--0..many sessions; users 1--0..1 profiles; users 1--0..many entries; entries 1--0..many prediction_history; users 1--0..many manager_invites in physical schema. login_attempts is independent. Keep legacy relationships visually distinguished if drawing a complete ER diagram. Active ER can show users/sessions/assessments plus independent login_attempts and explain retained legacy tables separately.

`database.connection()` uses parameterized SQLite SQL, a 15-second connection timeout, `sqlite3.Row`, and PRAGMA foreign_keys=ON. Successful operations commit together; errors roll back; connections always close. Initialization enables WAL and BEGIN IMMEDIATE, creates missing tables and indexes, and rejects a database with a newer schema version. It is additive initialization, not a general migration framework.

Backups use SQLite's online backup API and exclusive destination creation, so an existing backup cannot be silently overwritten. Source/destination equality is rejected. Committed WAL changes are included. No encryption at rest is implemented; JSON snapshot validity and most assessment domains are enforced at the API/predictor layer, not SQL JSON constraints.

## Authentication and security behavior

- Password hash: PBKDF2-HMAC-SHA256 with 600,000 iterations, random 16-byte salt (`token_hex(16)`), stored algorithm/rounds/salt/digest; verification uses `hmac.compare_digest`.
- Session token: `secrets.token_urlsafe(32)`; only SHA-256 token hash is stored. Cookie is named `workbloom_session`, HttpOnly, SameSite=Lax, path `/`, maximum age seven days. Secure flag is on only with `WORKBLOOM_SECURE_COOKIES=1`; default local development is HTTP.
- Expiry is fixed to seven days from login/registration, not sliding. Starting a session removes the requesting browser's old session and all expired session rows; multiple separate browser sessions may exist.
- All assessment reads/deletes scope by the authenticated user id; nonexistent/foreign ids both return 404. API JSON responses do not expose password hashes or session token hashes.
- Login rate limiting allows ten attempted verifications per hashed client-host/email bucket over 15 minutes. The eleventh and later attempt is 429. Increment uses an atomic SQLite upsert, and successful authentication clears the bucket. A dummy password hash is checked for nonexistent users.
- CORS allows credentialed requests only for localhost/127.0.0.1 ports 5173, 4173, 5180 and 5181. Write methods reject a supplied unapproved Origin with 403. This is an Origin check plus SameSite defense; do not call it a full dedicated CSRF-token mechanism. Requests without Origin are not rejected by this middleware.
- Responses normally receive `Cache-Control: no-store`. Early Origin-denial responses return before that header assignment.
- Missing/expired sessions return 401. Prediction exceptions are logged server-side and return generic 503 details; no failed assessment is inserted.
- Legacy invite tokens are hashed, expire after seven days, are revocable and grant read-only access to an explicitly selected field list. They have no role-based manager account system.
- No account-recovery/email-verification/MFA/admin access/rate limit on registration or prediction is implemented. No clinical validity, organizational pilot, production scaling or formal penetration test should be claimed from these unit/integration tests.

## Important compliance discrepancy

The actual delivered application uses SQLite in a web application. README explicitly acknowledges that the supplied FYP guidelines restrict SQLite to mobile applications. Report the implemented system honestly; call database migration or an institutional exception an unresolved submission requirement. Do not claim PostgreSQL/MySQL compliance or silently document a database that is not used.

## Evidence references

- `api.py:21` cookie, session and origin constants; `api.py:40` Origin middleware; `api.py:51` extra-field validation; `api.py:107` authentication dependency; `api.py:117` session creation; `api.py:152` login and throttling.
- `api.py:323` combined six-input assessment model; `api.py:334` creation; `api.py:352` listing; `api.py:359` deletion.
- `database.py:10` schema version; `database.py:19` transaction connection; `database.py:31` initialization; `database.py:46` online backup.
- `security.py:6` hashing iterations; `security.py:9` hashing; `security.py:15` constant-time verification; `security.py:26` token hashing.
- `sqlite_schema.sql:1` users; `:6` profiles; `:13` sessions; `:18` entries; `:30` prediction_history; `:37` manager_invites; `:42` login_attempts; `:45` assessments; `:53` indexes.
- `database_test_support.py` isolated temporary DB helper; `test_api.py` 14 API/storage test methods; `test_predict.py` five predictor/training-consistency methods; `test_concurrency.py` one concurrency method.

## Verification execution

Command: `.\\.venv\\Scripts\\python.exe -B -m unittest test_api test_predict test_concurrency` from project root. Test helper creates unique files under `data/tests` using WORKBLOOM_DB and removes test file/WAL/SHM afterward. Backup test also creates/removes one unique backup file. No real database contents are used.

Observed result on 30 September 2026: **20 tests passed in 23.247 seconds; process exit code 0.** Breakdown: 14 API/database integration tests, five prediction/validation/data-split tests and one concurrent-login regression test. Coverage includes persistence across login/app lifespans; repeated assessment creation and recommendation storage; deletion ownership; password and session hashing; input validation; cross-user access denial; atomic weekly updates and audit snapshots; preservation of original inputs; no writes after prediction failure; invite privacy/expiry/revocation; expired sessions; Origin rejection; throttling; backup integrity and overwrite protection; transaction rollback; cascading FK deletion; model output agreement; invalid values; category normalization; missing model rejection; group separation and fold-safe preprocessing; and 12 simultaneous failed logins yielding ten 401 responses and two 429 responses.

Non-failing output included the Starlette/httpx TestClient deprecation warning, a joblib/NumPy array-shape deprecation warning, a Windows physical-core lookup warning with logical-core fallback, and an intentionally mocked model-unavailability ERROR traceback from the negative-path test. These are not test failures. No load test, clinical validation, accessibility audit or usability study was executed in this backend review.

## Generated figures

`documentation/work/create_system_diagrams.py` generates ten code-native figures as both 240 dpi PNG and editable SVG in `documentation/assets`. Every figure was visually opened and inspected; one error-flow arrow was corrected before delivery. Native figure width is 5.7 inches; avoid enlarging only one dimension.

| Asset stem | Suggested report use |
|---|---|
| architecture | Full active application layers and storage. |
| use_case | Six active user use cases, including account and saved-result operations. |
| dfd_level0 | Context of the assessment subsystem only; six inputs + session in, saved assessment/error out. |
| dfd_level1 | Assessment validation, score/advice calculation, and persistence; identity and stores are explicit. |
| dfd_level2 | Decomposition of score/advice calculation, with model metadata and service-error path. |
| erd_active | Users, sessions, assessments and independent login_attempts; explicit cardinalities. |
| erd_legacy | Retained profile/entry/history/invite relationships, clearly labeled outside active UI. |
| conceptual_modules | Components/modules and Pydantic classes; explicitly a conceptual view, not a claim of an all-class implementation. |
| sequence_assessment | Successful authenticated submission, prediction before save, persisted result returned as 201. |
| activity_assessment | Main successful flow plus auth/input failure and model-unavailability branches. |

DFD scope rationale: these three figures document a balanced hierarchy for the central assessment operation. Account management, history retrieval and deletion are covered in architecture/use-case/API material; they are not silently included as unlabeled external flows in the assessment DFDs. Caption them as assessment-subsystem DFDs, not full-system DFDs.
