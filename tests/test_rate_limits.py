"""Rate limits on login, registration and the paid AI chat endpoint."""
import os
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.pop("ANTHROPIC_API_KEY", None)

from app import app, db, limiter  # noqa: E402
from database import User  # noqa: E402


class RateLimitTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        limiter.reset()
        self.client = app.test_client()

    def test_login_is_rate_limited(self):
        for _ in range(10):
            rv = self.client.post("/login", data={"username": "nobody", "password": "wrong"})
            self.assertEqual(rv.status_code, 200)
        rv = self.client.post("/login", data={"username": "nobody", "password": "wrong"})
        self.assertEqual(rv.status_code, 302)
        self.assertTrue(rv.headers["Location"].endswith("/login"))

    def test_login_page_get_is_not_limited(self):
        for _ in range(15):
            self.assertEqual(self.client.get("/login").status_code, 200)

    def test_chat_falls_back_without_key_and_is_limited(self):
        with app.app_context():
            user = User.query.filter_by(username="ratelimit").first()
            if user is None:
                user = User(username="ratelimit", email="ratelimit@example.com")
                user.set_password("Sweep-pass-123")
                db.session.add(user)
                db.session.commit()
        self.client.post("/login", data={"username": "ratelimit", "password": "Sweep-pass-123"})
        limiter.reset()
        rv = self.client.post("/api/chat", json={"message": "I need housing"})
        self.assertEqual(rv.status_code, 200)
        self.assertIn("reply", rv.get_json())
        for _ in range(19):
            self.client.post("/api/chat", json={"message": "x"})
        rv = self.client.post("/api/chat", json={"message": "x"})
        self.assertEqual(rv.status_code, 429)
        self.assertIn("error", rv.get_json())


if __name__ == "__main__":
    unittest.main()
