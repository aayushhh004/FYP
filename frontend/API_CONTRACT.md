# Simplified frontend API

Base URL: `http://localhost:8000/api` (override with `VITE_API_BASE_URL`). Requests include the session cookie.

- POST `/auth/register`: name, email, password; returns user and session cookie.
- POST `/auth/login`: email, password; returns user and session cookie.
- GET `/auth/me`: current user.
- POST `/auth/logout`: end session.
- POST `/assessments`: gender (Female/Male), company_type (Product/Service), wfh_setup (Yes/No), designation (integer 0-5), resource_allocation (integer 1-10), mental_fatigue (number 0-10). Returns 201 with `assessment` containing all inputs, id, prediction, model_name, model_version, created_at (UTC), recommendations {level, items}. Each call saves a new record. No profile setup required.
- GET `/assessments`: returns `assessments` belonging to the current user, newest first.
- DELETE `/assessments/{id}`: permanently deletes one assessment belonging to the signed-in user. Returns 200 with `{"ok": true}`; missing results and results owned by another user both return 404. Unauthenticated requests return 401. The frontend asks for confirmation and keeps the row if deletion fails.

Scores are displayed to two decimal places followed by `/ 1`. Stored predictions and recommendation thresholds retain full precision. Form answers remain in memory when navigating between the form and results; signing out or losing the session clears them. Reloading also clears the draft.

Validation errors return 422, unsigned requests 401, model failures 503. A failed prediction creates no record. The backend generates predictions and recommendations; the client cannot supply them.

Older profile, weekly entry and manager endpoints remain available for compatibility, but the simplified frontend does not call them.
