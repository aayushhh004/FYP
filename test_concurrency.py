"""SQLite regression coverage for concurrent login throttling."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app
import database
from database_test_support import temporary_database
from security import token_hash


class ConcurrentLoginTests(unittest.TestCase):
    def test_parallel_failed_logins_share_an_atomic_limit(self):
        with temporary_database(), TestClient(app) as client:
            start = Barrier(12, timeout=30)

            def attempt(_):
                start.wait()
                return client.post("/api/auth/login", json={
                    "email": "missing@example.com", "password": "wrong-password-123",
                }).status_code

            with patch("api.verify_password", return_value=False) as verify:
                with ThreadPoolExecutor(max_workers=12) as executor:
                    statuses = list(executor.map(attempt, range(12)))

            self.assertEqual(Counter(statuses), Counter({401: 10, 429: 2}))
            self.assertEqual(verify.call_count, 10)
            with database.connection() as db:
                saved = db.execute("SELECT count FROM login_attempts WHERE key=?",
                                   (token_hash("testclient:missing@example.com"),)).fetchone()
            self.assertEqual(saved["count"], 12)


if __name__ == "__main__":
    unittest.main()
