import os
import tempfile
import uuid
import unittest
from datetime import date

# Point the app at a throwaway sqlite DB before importing it (engine is built at import time).
_fd, _path = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{_path}"

from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402
from backend.database import init_db  # noqa: E402


def new_user():
    return {
        "email": f"test{uuid.uuid4().hex[:8]}@example.com",
        "password": "SecurePass123",
        "full_name": "Test User",
    }


class SimpleProjectBackendTest(unittest.TestCase):
    def setUp(self):
        init_db()  # lifespan isn't run unless TestClient is used as a context manager
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()

    def _login(self, email, password):
        r = self.client.post("/api/v1/auth/login", json={"email": email, "password": password})
        self.assertEqual(r.status_code, 200, r.text)
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    def test_health(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"status": "ok"})

    def test_register_login_me_logout(self):
        u = new_user()
        r = self.client.post("/api/v1/auth/register", json=u)
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["email"], u["email"])

        headers = self._login(u["email"], u["password"])
        r = self.client.get("/api/v1/auth/me", headers=headers)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["email"], u["email"])

        r = self.client.post("/api/v1/auth/logout")
        self.assertEqual(r.status_code, 200, r.text)

    def test_bad_login_rejected(self):
        u = new_user()
        self.client.post("/api/v1/auth/register", json=u)
        r = self.client.post("/api/v1/auth/login", json={"email": u["email"], "password": "wrong"})
        self.assertEqual(r.status_code, 401, r.text)

    def test_duplicate_register_rejected(self):
        u = new_user()
        self.client.post("/api/v1/auth/register", json=u)
        r = self.client.post("/api/v1/auth/register", json=u)
        self.assertEqual(r.status_code, 409, r.text)

    def test_sources_crud(self):
        u = new_user()
        self.client.post("/api/v1/auth/register", json=u)
        headers = self._login(u["email"], u["password"])

        r = self.client.post("/api/v1/sources", json={"source_type": "chatgpt", "name": "My ChatGPT"}, headers=headers)
        self.assertEqual(r.status_code, 201, r.text)
        src = r.json()
        self.assertEqual(src["name"], "My ChatGPT")
        self.assertEqual(src["connection_status"], "pending")

        r = self.client.get("/api/v1/sources", headers=headers)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertGreaterEqual(len(r.json()), 1)

        r = self.client.delete(f"/api/v1/sources/{src['id']}", headers=headers)
        self.assertEqual(r.status_code, 200, r.text)

        r = self.client.get("/api/v1/sources", headers=headers)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(len(r.json()), 0)

    def test_conversations_upload_and_list(self):
        u = new_user()
        self.client.post("/api/v1/auth/register", json=u)
        headers = self._login(u["email"], u["password"])

        r = self.client.post(
            "/api/v1/conversations/upload",
            files={"file": ("conv.json", b"{}", "application/json")},
            headers=headers,
        )
        self.assertEqual(r.status_code, 202, r.text)
        self.assertIn("upload_id", r.json())

        r = self.client.get("/api/v1/conversations", headers=headers)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIn("conversations", r.json())

    def test_plans_generate_and_list(self):
        u = new_user()
        self.client.post("/api/v1/auth/register", json=u)
        headers = self._login(u["email"], u["password"])

        r = self.client.post(
            "/api/v1/plans/generate",
            json={"title": "Winter Plan", "start_date": "2026-12-10", "end_date": "2026-12-12", "daily_hours": 2},
            headers=headers,
        )
        self.assertEqual(r.status_code, 201, r.text)
        plan = r.json()
        self.assertEqual(plan["title"], "Winter Plan")
        self.assertIn("tasks", plan)

        r = self.client.get("/api/v1/plans", headers=headers)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertGreaterEqual(len(r.json()), 1)

    def test_activities_start_stop(self):
        u = new_user()
        self.client.post("/api/v1/auth/register", json=u)
        headers = self._login(u["email"], u["password"])

        r = self.client.post("/api/v1/activities/start", json={"title": "Reading"}, headers=headers)
        self.assertEqual(r.status_code, 201, r.text)
        act = r.json()
        self.assertEqual(act["status"], "in_progress")

        r = self.client.post(f"/api/v1/activities/{act['id']}/stop", headers=headers)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["status"], "completed")
        self.assertIsNotNone(r.json()["duration_minutes"])

    def test_analytics_daily(self):
        u = new_user()
        self.client.post("/api/v1/auth/register", json=u)
        headers = self._login(u["email"], u["password"])

        r = self.client.get("/api/v1/analytics/daily", headers=headers)
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertEqual(body["date"], date.today().isoformat())
        self.assertIn("total_study_time_minutes", body)
        self.assertIn("completion_percentage", body)


if __name__ == "__main__":
    unittest.main()
