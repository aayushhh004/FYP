
# WorkBloom

A simple employee burnout prediction project.

**Sign in -> fill one form -> see burn rate and recommendations -> automatically save to SQLite.**

Stack: React + Vite frontend, Python FastAPI backend, SQLite database, and a trained scikit-learn regression pipeline.

## First-time setup

Install Python 3.13 and Node.js/npm. SQLite is included with Python. The backend automatically creates or opens `data/workbloom.sqlite3`; no database credentials or separate database server are required. See [SQLITE_SETUP.md](SQLITE_SETUP.md) for storage details and how to view accounts.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B database.py init
cd frontend
npm ci
```

Initialization creates missing tables and preserves existing accounts and results. The backend also initializes the database automatically on startup.

## Run the project

Open two terminals in the project folder.

Backend:
```powershell
.\.venv\Scripts\python.exe -B api.py
```

Frontend:
```powershell
cd frontend
npm run dev
```

Open http://localhost:5173. Create an account, enter all six fields, and click **Predict my burnout score**. The results page shows the model estimate and recommendations. Previous results are available below the form. Each submission saves a separate record, even on the same day.

The back button and WorkBloom logo return to the form with your answers intact. Draft answers clear when you sign out, your session expires, or you reload. Expand **Previous results** to reopen a result or choose **Delete result**, then **Delete permanently** to remove it. Deletion removes only the selected assessment from your account; it cannot be undone through the app.

For an existing model-compatible virtual environment, `requirements-api.txt` adds the API dependencies. `requirements.txt` also includes the model's Python dependencies for a fresh installation.

## The main files

| File | Purpose |
| --- | --- |
| `train.py` | Train and compare models using the existing dataset. |
| `model_pipeline.py` | Prepare model inputs consistently during training and prediction. |
| `predict.py` | Load the saved model and calculate a burn rate. |
| `recommendations.py` | Choose general work-planning suggestions from the predicted score. |
| `api.py` | Receive form data, run prediction, and save the result. |
| `database.py` | Open the local SQLite file and commit or roll back transactions. |
| `sqlite_schema.sql` | Define SQLite tables, indexes, foreign keys and input constraints. |
| `frontend/src/App.jsx` | Sign-in, prediction form, results and previous results. |
| `frontend/src/pages/Assessment.jsx` | The single six-field form. |
| `frontend/src/pages/Results.jsx` | Burn rate and recommendations. |
| `frontend/src/pages/History.jsx` | Previous results, deletion confirmation and retry handling. |
| `legacy/` | Older code/documentation kept for reference. |

## Inputs and results

The trained model requires gender, company type, work-from-home setup, designation code (0-5), resource allocation (integer 1-10), and mental fatigue (0-10). Higher designation codes represent higher organizational levels, but the dataset supplies no job-title mapping. Gender categories reflect the available training dataset. Product companies mainly develop or sell products; service companies mainly provide services to clients.

The [source dataset](https://www.kaggle.com/datasets/blurredmachine/are-your-employees-burning-out) describes resource allocation as assigned working hours but does not specify a daily or weekly period. Use the original 1-10 dataset values for demonstrations; do not invent a conversion from weekly hours or map job titles to codes without documentation. The form explains these limits under **How should I choose these values?**

The result is a numerical estimate on the dataset's 0-1 scale, not a probability or diagnosis. The screen shows two decimal places (for example, `0.44 / 1`); the database and recommendation rules use the unrounded prediction. The current model is Histogram Gradient Boosting, with held-out R-squared about 0.9131 and mean absolute error about 0.0473. See `training_report.json` for full results.

Recommendations are **simple project rules**, not text learned by the model: below 0.3 gives lower-score suggestions; 0.3 to below 0.6 gives middle-score suggestions; 0.6 and above gives higher-score suggestions. These thresholds are not clinically validated. Predictions outside 0-1 are flagged for review rather than silently clipped.

## Database

The API opens `data/workbloom.sqlite3` and creates missing tables automatically. The file path is relative to the project, so starting Python from another directory does not create another database. An optional terminal environment variable `WORKBLOOM_DB` can select a different file; tests use this to isolate their data. Accounts use hashed passwords and an HttpOnly session cookie. Each new submission stores its six inputs, score, model name/version, exact recommendation text and UTC timestamp in `assessments`, linked to the signed-in user. Users can only retrieve their own results.

Existing SQLite accounts and results are preserved. The simplified screen lists `assessments`. The `entries` and `prediction_history` tables support the older weekly endpoints. SQLite schema version 2 is recorded using `PRAGMA user_version`.

Create a restorable SQLite backup using a new filename:
```powershell
.\.venv\Scripts\python.exe -B database.py backup backups/workbloom.sqlite3
```

The backup includes committed changes in the write-ahead log. Keep the main database and its `-wal` / `-shm` sidecar files together while the app is running. See [SQLITE_SETUP.md](SQLITE_SETUP.md) for viewing and restoring data.

## Training

Training has already been completed. You do not train again when someone submits a form. To intentionally retrain:
```powershell
.\.venv\Scripts\python.exe -B train.py
```

Training uses the raw `employee_burnout.csv`, excludes missing target values, separates train/test groups, and compares six candidates using five-fold cross-validation. Missing input values are handled inside the training pipeline. The selected model is evaluated on the held-out test set and saved under `saved_models/releases/`. `saved_models/active_model.json` identifies the model used by the API. Historical preprocessing scripts and model files are not required for this flow.

## Checks

```powershell
.\.venv\Scripts\python.exe -B -m unittest test_api test_predict test_concurrency
cd frontend
npm run build
npm test
```

API and browser tests use separate SQLite files under `data/tests`, never the application's database. No database account setup is required. Run `npx playwright install chromium` if the test browser is missing.

This is a local final-year project. Deployment would additionally require HTTPS, secure cookies (`WORKBLOOM_SECURE_COOKIES=1`), deployment-specific allowed origins and an account recovery process.

The supplied FYP guidelines restrict SQLite to mobile applications. This local web-app configuration does not meet that database requirement without an approved exception.
=======
# FYP
final year project

