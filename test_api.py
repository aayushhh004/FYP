"""Integration tests use separate SQLite databases, never your real accounts."""
import json
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
import sqlite3
from sqlite3 import IntegrityError
from contextlib import closing
from api import app, COOKIE
import database
from database_test_support import temporary_database
from predict import predict_details

PROFILE = dict(gender="Female", company_type="Service", wfh_setup="Yes", designation=2)
SCORES = dict(resource_allocation=5, mental_fatigue=6.5)
PASSWORD = "A-test-password-123"


class DatabaseAPITests(unittest.TestCase):
    def setUp(self):
        self.resources = ExitStack()
        self.addCleanup(self.resources.close)
        self.resources.enter_context(temporary_database())
        self.client = self.resources.enter_context(TestClient(app))

    def register(self, email="alex@example.com"):
        return self.client.post("/api/auth/register", json=dict(name="Alex", email=email, password=PASSWORD))

    def setup_profile(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.client.put("/api/profile", json=PROFILE).status_code, 200)

    def test_real_prediction_matches_selected_pipeline_and_persists(self):
        self.setup_profile()
        response = self.client.post("/api/entries", json={**SCORES, "notes": "Private reflection"})
        self.assertEqual(response.status_code, 200, response.text)
        entry = response.json()["entry"]
        expected = predict_details(**PROFILE, **SCORES)
        self.assertAlmostEqual(entry["prediction"], expected["burn_rate"], places=12)
        self.assertEqual(entry["model_version"], expected["model_version"])
        self.assertEqual(self.client.get("/api/entries").json()["entries"][0]["id"], entry["id"])
        self.client.post("/api/auth/logout")
        self.assertEqual(self.client.get("/api/entries").status_code, 401)
        self.assertEqual(self.client.post("/api/auth/login", json=dict(email="alex@example.com", password=PASSWORD)).status_code, 200)
        self.assertEqual(self.client.get("/api/entries").json()["entries"][0]["notes"], "Private reflection")
        # A new app lifespan uses the same database, rather than resetting its data.
        cookie = self.client.cookies.get(COOKIE)
        with TestClient(app) as restarted:
            restarted.cookies.set(COOKIE, cookie)
            self.assertEqual(len(restarted.get("/api/entries").json()["entries"]), 1)

    def test_simple_assessments_save_every_submission_with_advice(self):
        from recommendations import recommendations_for
        self.register()
        payload = {**PROFILE, **SCORES}
        first = self.client.post("/api/assessments", json=payload)
        self.assertEqual(first.status_code, 201, first.text)
        result = first.json()["assessment"]
        self.assertAlmostEqual(result["prediction"], predict_details(**payload)["burn_rate"])
        self.assertEqual(result["recommendations"], recommendations_for(result["prediction"]))
        self.assertEqual(self.client.post("/api/assessments", json=payload).status_code, 201)
        self.assertEqual(len(self.client.get("/api/assessments").json()["assessments"]), 2)
        with database.connection() as db:
            saved = db.execute("SELECT recommendations_json FROM assessments WHERE id=?", (result["id"],)).fetchone()["recommendations_json"]
        self.assertEqual(json.loads(saved), result["recommendations"])
        self.assertEqual(self.client.post("/api/assessments", json={**payload, "mental_fatigue": 11}).status_code, 422)
        with patch("api.predict_details", side_effect=RuntimeError("unavailable")):
            self.assertEqual(self.client.post("/api/assessments", json=payload).status_code, 503)
        self.assertEqual(len(self.client.get("/api/assessments").json()["assessments"]), 2)
        self.client.post("/api/auth/logout")
        self.assertEqual(self.client.get("/api/assessments").status_code, 401)
        self.register("other@example.com")
        self.assertEqual(self.client.get("/api/assessments").json()["assessments"], [])
        for score, level in [(0, "Lower score"), (.3, "Middle score"), (.6, "Higher score"), (1, "Higher score"), (1.1, "Outside expected range")]:
            self.assertEqual(recommendations_for(score)["level"], level)

    def test_delete_assessment_checks_ownership_and_preserves_other_records(self):
        self.register()
        payload = {**PROFILE, **SCORES}
        first = self.client.post("/api/assessments", json=payload).json()["assessment"]["id"]
        second = self.client.post("/api/assessments", json=payload).json()["assessment"]["id"]
        endpoint = "/api/assessments/" + first
        self.client.post("/api/auth/logout")
        self.assertEqual(self.client.delete(endpoint).status_code, 401)
        self.register("other@example.com")
        other = self.client.post("/api/assessments", json=payload).json()["assessment"]["id"]
        self.assertEqual(self.client.delete(endpoint).status_code, 404)
        self.assertEqual(self.client.delete("/api/assessments/999999999").status_code, 404)
        self.client.post("/api/auth/logout")
        self.client.post("/api/auth/login", json=dict(email="alex@example.com", password=PASSWORD))
        self.assertEqual(self.client.delete(endpoint, headers={"Origin": "https://unrelated.example"}).status_code, 403)
        self.assertEqual(len(self.client.get("/api/assessments").json()["assessments"]), 2)
        deleted = self.client.delete(endpoint)
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(deleted.json(), {"ok": True})
        self.assertEqual(self.client.delete(endpoint).status_code, 404)
        self.assertEqual([row["id"] for row in self.client.get("/api/assessments").json()["assessments"]], [second])
        with database.connection() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"], 2)
            ids = {str(row["id"]) for row in db.execute("SELECT id FROM assessments").fetchall()}
            self.assertEqual(ids, {second, other})

    def test_password_and_session_are_hashed(self):
        response = self.register()
        self.assertIn("HttpOnly", response.headers["set-cookie"])
        self.assertIn("SameSite=lax", response.headers["set-cookie"])
        with database.connection() as db:
            password = db.execute("SELECT password_hash FROM users").fetchone()["password_hash"]
            token = db.execute("SELECT token_hash FROM sessions").fetchone()["token_hash"]
        self.assertNotIn(PASSWORD, password)
        self.assertNotEqual(token, self.client.cookies.get(COOKIE))
        self.assertEqual(self.client.post("/api/auth/login", json=dict(email="alex@example.com", password="wrong-password")).status_code, 401)
        self.assertEqual(self.register().status_code, 409)

    def test_two_scores_require_an_account_and_profile(self):
        self.assertEqual(self.client.post("/api/entries", json=SCORES).status_code, 401)
        self.register()
        self.assertEqual(self.client.post("/api/entries", json=SCORES).status_code, 409)
        self.client.put("/api/profile", json=PROFILE)
        for field, value in [("resource_allocation", 0), ("resource_allocation", 2.5),
                             ("resource_allocation", True), ("mental_fatigue", 11), ("user_id", 99),
                             ("prediction", .01)]:
            with self.subTest(field=field):
                self.assertEqual(self.client.post("/api/entries", json={**SCORES, field:value}).status_code, 422)

    def test_user_cannot_read_another_users_entry(self):
        self.setup_profile()
        entry_id = self.client.post("/api/entries", json=SCORES).json()["entry"]["id"]
        self.client.post("/api/auth/logout")
        self.register("other@example.com")
        self.assertEqual(self.client.get("/api/entries").json()["entries"], [])
        self.assertEqual(self.client.get("/api/entries/" + entry_id).status_code, 404)

    def test_week_update_is_atomic_and_records_prediction_audit(self):
        self.setup_profile()
        first = self.client.post("/api/entries", json=SCORES).json()["entry"]
        second = self.client.post("/api/entries", json={**SCORES, "mental_fatigue": 9.0}).json()["entry"]
        self.assertEqual(first["id"], second["id"])
        self.assertNotEqual(first["prediction"], second["prediction"])
        self.assertEqual(len(self.client.get("/api/entries").json()["entries"]), 1)
        with database.connection() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS total FROM prediction_history").fetchone()["total"], 2)

    def test_profile_changes_do_not_rewrite_old_input_snapshots(self):
        self.setup_profile()
        self.client.post("/api/entries", json=SCORES)
        self.client.put("/api/profile", json={**PROFILE, "designation": 4})
        self.assertEqual(self.client.get("/api/entries").json()["entries"][0]["designation"], 2)
        self.assertEqual(self.client.get("/api/profile").json()["profile"]["designation"], 4)

    def test_failed_prediction_does_not_write_an_entry(self):
        self.setup_profile()
        with patch("api.predict_details", side_effect=FileNotFoundError("private-path")):
            with self.assertLogs(level="ERROR"):
                response = self.client.post("/api/entries", json=SCORES)
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private-path", response.text)
        self.assertEqual(self.client.get("/api/entries").json()["entries"], [])

    def test_invite_privacy_expiry_and_revocation(self):
        self.setup_profile()
        self.client.post("/api/entries", json={**SCORES, "notes":"Never share this"})
        token = self.client.post("/api/manager-invites").json()["token"]
        with TestClient(app) as manager:
            result = manager.get("/api/manager-invites/" + token)
            self.assertEqual(result.status_code, 200)
            self.assertNotIn("Never share this", result.text)
            self.assertNotIn("email", result.text)
            self.assertNotIn("gender", result.text)
            self.assertEqual(manager.post("/api/entries", json=SCORES).status_code, 401)
            self.client.delete("/api/manager-invites")
            self.assertEqual(manager.get("/api/manager-invites/" + token).status_code, 404)
            token = self.client.post("/api/manager-invites").json()["token"]
            with database.connection() as db:
                db.execute("UPDATE manager_invites SET expires_at=0")
            self.assertEqual(manager.get("/api/manager-invites/" + token).status_code, 404)

    def test_session_expiry_csrf_and_login_throttling(self):
        self.register()
        with database.connection() as db:
            db.execute("UPDATE sessions SET expires_at=0")
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        self.assertEqual(self.client.post("/api/auth/logout", headers={"Origin":"https://unrelated.example"}).status_code, 403)
        for _ in range(10):
            self.assertEqual(self.client.post("/api/auth/login", json=dict(email="missing@example.com", password=PASSWORD)).status_code, 401)
        self.assertEqual(self.client.post("/api/auth/login", json=dict(email="missing@example.com", password=PASSWORD)).status_code, 429)

    def test_database_backup_preserves_records_without_overwriting(self):
        self.setup_profile()
        self.client.post("/api/entries", json=SCORES)
        self.client.post("/api/assessments", json={**PROFILE, **SCORES})
        destination = Path(__file__).resolve().parent / "data" / ("test-backup-" + uuid4().hex + ".sqlite3")
        for suffix in ("", "-wal", "-shm"):
            self.addCleanup(Path(str(destination) + suffix).unlink, missing_ok=True)
        backup = database.backup(destination)
        with closing(sqlite3.connect(backup.as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            for table in ("users", "entries", "prediction_history", "assessments"):
                self.assertEqual(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT email FROM users").fetchone()[0], "alex@example.com")
        with self.assertRaises(FileExistsError):
            database.backup(backup)
        with self.assertRaises(ValueError):
            database.backup(database.database_path())

    def test_transaction_rolls_back_all_writes_after_a_database_error(self):
        with self.assertRaises(IntegrityError):
            with database.connection() as db:
                db.execute("INSERT INTO users(name,email,password_hash) VALUES (?,?,?)",
                           ("Rollback", "rollback@example.com", "test-hash"))
                db.execute("INSERT INTO profiles(user_id,gender,company_type,wfh_setup,designation) "
                           "VALUES (?,?,?,?,?)",
                           (999999999, "Female", "Service", "Yes", 2))
        with database.connection() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"], 0)

    def test_deleting_a_user_cascades_to_related_rows(self):
        self.setup_profile()
        self.client.post("/api/entries", json=SCORES)
        self.client.post("/api/assessments", json={**PROFILE, **SCORES})
        self.client.post("/api/manager-invites")
        tables = ("profiles", "sessions", "entries", "prediction_history", "manager_invites", "assessments")
        with database.connection() as db:
            for table in tables:
                self.assertEqual(db.execute(f"SELECT COUNT(*) AS total FROM `{table}`").fetchone()["total"], 1)
            db.execute("DELETE FROM users WHERE email=?", ("alex@example.com",))
        with database.connection() as db:
            for table in tables:
                self.assertEqual(db.execute(f"SELECT COUNT(*) AS total FROM `{table}`").fetchone()["total"], 0)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)


if __name__ == "__main__":
    unittest.main()
