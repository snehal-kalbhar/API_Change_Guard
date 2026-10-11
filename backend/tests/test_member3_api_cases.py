import json
import unittest
from pathlib import Path

from app import create_app


FIXTURES = Path(__file__).parent / "fixtures"


class Member3APICases(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def test_health_endpoint_returns_success(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["status"], "running")

    def test_baseline_contains_users_endpoint(self):
        with (FIXTURES / "baseline.json").open(encoding="utf-8-sig") as file:
            spec = json.load(file)

        self.assertIn("/api/users", spec["paths"])
        self.assertIn("get", spec["paths"]["/api/users"])

    def test_modified_spec_removes_users_endpoint(self):
        with (FIXTURES / "modified.json").open(encoding="utf-8-sig") as file:
            spec = json.load(file)

        self.assertEqual(spec["paths"], {})

    def test_both_fixtures_are_valid_openapi_documents(self):
        for filename in ("baseline.json", "modified.json"):
            with (FIXTURES / filename).open(encoding="utf-8-sig") as file:
                spec = json.load(file)

            self.assertTrue(spec["openapi"].startswith("3."))
            self.assertIsInstance(spec["paths"], dict)


if __name__ == "__main__":
    unittest.main()
