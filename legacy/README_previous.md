# WorkBloom: Employee Wellbeing and Burnout Prediction

WorkBloom now has real accounts, a SQLite database, and a newly trained model.
The weekly form has only **two required scores**. Four stable work details are
saved once in your profile.

## Run the project

From the FYP folder, open two PowerShell terminals.

Terminal 1 - backend:

```powershell
.\.venv\Scripts\python.exe -B api.py
```

Terminal 2 - frontend:

```powershell
cd frontend
npm run dev
```

Open **http://127.0.0.1:5173**. Create your own account. The previous preview
accepted any password; the new system verifies real account credentials.

1. Register with your name, email and password.
2. Save your work profile: gender, company type, WFH setup and designation code.
3. Enter resource allocation (1-10) and mental fatigue (0-10).
4. Select **Get my prediction**. The result and its inputs are saved to your account.

The week is set automatically. A private note and a different week are optional.
Saving the same week updates that week's entry; previous predictions remain in an
audit table. Signing out does not delete records.

## How it works

```text
Two weekly scores + your saved profile
                 |
                 v
Python API -> selected preprocessing/model pipeline -> Burn Rate
                 |
                 v
SQLite database -> dashboard and prediction history
```

The shorter form does not guess or discard required model inputs. The backend
combines the two new scores with the four saved profile values. Resource allocation
is the dataset's score, not hours worked. Job-title mappings for designation
codes 0-5 are not defined by this dataset.

## Actual training performed

The corrected train.py reads **employee_burnout.csv**, not the previously filled
CSV files. Missing Burn Rate labels are excluded.

- 21,626 labeled records.
- 17,278 training records and 4,348 held-out test records.
- Identical raw input records are kept in the same split/fold.
- Five-fold grouped cross-validation compares six candidates.
- Median imputation, category encoding and scaling are fitted only within each
  training fold using a scikit-learn Pipeline.
- The candidate with the lowest mean validation RMSE is selected.
- Only the selected model is evaluated on the untouched test set.
- Preprocessing and the selected estimator are saved together.
- The served model is the same training-only fitted model that was evaluated;
  it is not subsequently refitted on the test records.

The six candidates are Mean baseline, Ridge Regression, Random Forest, Extra
Trees, Gradient Boosting and Histogram Gradient Boosting.

**Selected model: Histogram Gradient Boosting**

| Metric | Result |
| --- | --- |
| Mean validation RMSE | 0.05910 |
| Held-out test MAE | 0.04729 |
| Held-out test RMSE | 0.05987 |
| Held-out test R² | 0.91307 |

MAE is the average absolute error on the 0-1 Burn Rate scale. R² is not a
classification accuracy percentage. This is the best of the compared candidates
under this evaluation protocol, not a guarantee for every employee.

Example: Female / Service / WFH Yes / designation 2 / resource allocation 5 /
mental fatigue 6.5 now returns approximately **0.4969** from the new model.

See [model_comparison.csv](model_comparison.csv) for validation scores and
[training_report.json](training_report.json) for test metrics and limitations.
The original training code and comparison were preserved in legacy/.
Old root model files, filled datasets and ANN logs are historical artifacts and
are no longer used by the running app.

To retrain:

```powershell
.\.venv\Scripts\python.exe -B train.py
```

A new version is saved under saved_models/releases/. The active_model.json
pointer selects the model used by predict.py. New predictions use the selected
version automatically; old entries keep their original prediction, model version
and input snapshot. Do not repeatedly tune against the final test score.

## Database

**SQLite** is appropriate for this local, single-machine FYP: it needs no extra
database server, supports SQL transactions, and is included with Python.

Default file: **data/workbloom.sqlite3**, created automatically on backend startup.

| Table | Purpose |
| --- | --- |
| users | Account names/emails and salted password hashes |
| profiles | Four saved model inputs per user |
| sessions | Hashed session tokens and expiration |
| entries | One current prediction per employee/week |
| prediction_history | Audit record of each saved prediction |
| manager_invites | Hashed, expiring read-only share tokens |
| login_attempts | Login rate limiting |

Queries use SQL parameters. Foreign keys and unique constraints protect links
between records. Writes use transactions. WAL mode allows reads while another
request writes. Connections are closed after each operation.

Passwords use PBKDF2-HMAC-SHA256 with unique salts and 600,000 iterations.
Sessions use random tokens in HttpOnly, SameSite cookies; token hashes and expiry
are stored on the server. Private API routes enforce account ownership. Requests
from unapproved browser origins are rejected.

The database is excluded from Git. Keep it private. For a different location,
set WORKBLOOM_DB before starting Python. Use a local disk rather than simultaneous
multi-device access to a live database file.

Back up committed data safely (from FYP, use a new backup filename each time):

```powershell
.\.venv\Scripts\python.exe -B database.py backups/workbloom-backup.sqlite3
```

To restore, stop the backend and start it with WORKBLOOM_DB pointing at the
backup file. For example:

```powershell
$env:WORKBLOOM_DB = "C:\path\to\workbloom-backup.sqlite3"
.\.venv\Scripts\python.exe -B api.py
```

## Manager access

In **Profile & sharing**, create a read-only link for your own progress.
The link expires in 7 days and can be revoked. Creating a new link invalidates
the old link. Anyone holding a valid link can see your name and weekly score
summary, but never your email, demographic profile, or private notes.

This is employee-authorized sharing of one employee's history, not an
organization-wide manager account or a team administration system.

## Code map

- train.py: training, model comparison, held-out evaluation and versioned saving.
- model_pipeline.py: raw feature names and reusable preprocessing.
- predict.py: loads the selected model and predicts from six validated inputs.
- api.py: accounts, profile, entries, prediction and share-link routes.
- database.py: schema initialization, transactions and backup.
- security.py: password and session-token helpers.
- frontend/src/pages/: one component per screen.
- frontend/src/services/api.js: shared HTTP request helper.
- test_api.py / test_predict.py: isolated backend and model checks.
- frontend/tests/: desktop and mobile browser journeys.

The browser never connects directly to SQLite. It asks the API to read or write
only the current account's records.

## Dependencies and checks

The existing .venv contains the model-compatible learning libraries. To add API
dependencies if needed:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-api.txt
```

```powershell
.\.venv\Scripts\python.exe -B -m unittest test_api test_predict -v
cd frontend
npm install
npm run build
npx playwright install chromium
npm test
```

Backend tests use temporary databases. Browser tests use a separate database
under data/tests/, Python port 8001 and frontend port 5180. They never use your
real account database.

## Limits

This is a local FYP application. Email verification, password recovery,
organization-wide roles and public HTTPS deployment are not implemented.
For deployment, use HTTPS, secure cookies (WORKBLOOM_SECURE_COOKIES=1), explicit
deployment origins, and managed database/backup arrangements. PostgreSQL becomes
appropriate for a larger multi-server deployment; SQLite is not universally the
best database for every scale.

The model has internal held-out validation only, not independent validation on
another organization. It estimates a dataset score, not a diagnosis/probability.

Implementation references: [scikit-learn pipelines](https://sklearn.org/stable/modules/compose.html),
[Python SQLite](https://docs.python.org/3.13/library/sqlite3.html),
[OWASP password storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).
