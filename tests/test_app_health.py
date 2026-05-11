from __future__ import annotations

import importlib
import os
import unittest

from fastapi.testclient import TestClient

from APP.Utils.Config.AppConfig import clearSettingsCache
from APP.Utils.Database.DatabaseConfig import resetDatabaseState


class ApplicationIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.originalEnv = os.environ.copy()

        os.environ.update(
            {
                "APP_ENV": "test",
                "APP_VERSION": "test-build",
                "DB_URL": "sqlite+pysqlite:///:memory:",
                "DOCS_ENABLED": "false",
                "RUN_MIGRATIONS_ON_STARTUP": "false",
                "AUTO_INITIALIZE_SCHEMA": "true",
                "BOOTSTRAP_ADMIN_ENABLED": "true",
                "BOOTSTRAP_ADMIN_USERNAME": "admin",
                "BOOTSTRAP_ADMIN_PASSWORD": "admin12345",
                "BOOTSTRAP_ADMIN_EMAIL": "admin@example.com",
                "BOOTSTRAP_SAMPLE_DATA_ENABLED": "false",
                "JWT_SECRET": "test-secret-value",
                "CORS_ALLOWED_ORIGIN_PATTERNS": "http://localhost:3000",
                "TRUSTED_HOSTS": "testserver,localhost,127.0.0.1",
            }
        )

        clearSettingsCache()
        resetDatabaseState()

        import MainApplication

        self.mainApplication = importlib.reload(MainApplication)

    def tearDown(self) -> None:
        resetDatabaseState()
        clearSettingsCache()
        os.environ.clear()
        os.environ.update(self.originalEnv)

    def test_live_and_ready_health_endpoints(self) -> None:
        with TestClient(self.mainApplication.createApp()) as client:
            liveResponse = client.get("/health/live")
            readyResponse = client.get("/health/ready")

        self.assertEqual(liveResponse.status_code, 200)
        self.assertEqual(liveResponse.json()["status"], "ok")
        self.assertEqual(readyResponse.status_code, 200)
        self.assertEqual(readyResponse.json()["database"], "ok")

    def test_unauthenticated_error_shape_is_consistent(self) -> None:
        with TestClient(self.mainApplication.createApp()) as client:
            response = client.get("/api/students")

        self.assertEqual(response.status_code, 401)
        payload = response.json()
        self.assertEqual(payload["code"], "authentication_required")
        self.assertIn("requestId", payload)

    def test_login_returns_token_and_dashboard_contract(self) -> None:
        with TestClient(self.mainApplication.createApp()) as client:
            response = client.post(
                "/api/auth/login",
                json={"username": "admin", "password": "admin12345"},
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("token", payload)
        self.assertEqual(payload["role"], "Admin")
        self.assertIn("dashboard", payload)
