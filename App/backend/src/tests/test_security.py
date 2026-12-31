import unittest
from unittest.mock import patch

from app import app


class SecurityApiTests(unittest.TestCase):
    def test_protected_api_requires_authentication(self):
        with patch.dict(app.config, {"TESTING": False}):
            response = app.test_client().get(
                "/api/v1/logs/stats",
                headers={"Accept": "application/json"},
            )

        self.assertEqual(response.status_code, 401)
        self.assertIn("sign in", response.get_json()["response"]["errors"][0])

