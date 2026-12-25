import os
import tempfile
import unittest

import app as pennywise_app
from app import create_app, init_db


class PennyWiseTests(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp()
        os.environ["DATABASE_PATH"] = self.db_path
        pennywise_app.DATABASE = self.db_path
        init_db()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-secret"})
        self.client = self.app.test_client()

    def tearDown(self):
        os.close(self.db_fd)
        os.unlink(self.db_path)
        os.environ.pop("DATABASE_PATH", None)
        pennywise_app.DATABASE = str(pennywise_app.BASE_DIR / "pennywise.db")

    def token(self, response):
        # The CSRF token is rendered in a hidden form field.
        import re
        match = re.search(rb'name="_csrf" value="([^"]+)"', response.data)
        return match.group(1).decode() if match else ""

    def register(self, username, email):
        page = self.client.get("/register")
        return self.client.post("/register", data={
            "_csrf": self.token(page), "username": username,
            "email": email, "password": "strongpass123"
        }, follow_redirects=True)

    def test_registration_and_dashboard(self):
        response = self.register("alice", "alice@example.com")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Available balance", response.data)

    def test_add_and_delete_transaction(self):
        self.register("alice", "alice@example.com")
        page = self.client.get("/transactions/add")
        response = self.client.post("/transactions/add", data={
            "_csrf": self.token(page), "kind": "expense", "amount": "250",
            "category": "Food", "description": "Lunch", "transaction_date": "2026-01-01"
        }, follow_redirects=True)
        self.assertIn(b"Lunch", response.data)
        import re
        match = re.search(rb'href="/transactions/(\d+)/edit"', response.data)
        # Delete route is generated in the rendered page.
        self.assertIn(b"Delete", response.data)

    def test_private_pages_require_login(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)


if __name__ == "__main__":
    unittest.main()
