from __future__ import annotations

import unittest

from pydantic import ValidationError

from APP.Utils.Config.AppConfig import DEFAULT_JWT_SECRET, Settings


class SettingsValidationTests(unittest.TestCase):
    def test_production_rejects_default_secret(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(
                _env_file=None,
                appEnv="production",
                jwtSecret=DEFAULT_JWT_SECRET,
                corsAllowedOriginPatterns="https://cms.example.com",
                trustedHosts="cms.example.com",
            )

    def test_production_rejects_wildcard_cors(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(
                _env_file=None,
                appEnv="production",
                jwtSecret="super-secret-production-value",
                corsAllowedOriginPatterns="*",
                trustedHosts="cms.example.com",
            )

    def test_settings_reject_non_positive_refresh_token_days(self) -> None:
        with self.assertRaises(ValidationError):
            Settings(
                _env_file=None,
                refreshTokenExpirationDays=0,
            )

    def test_production_accepts_hardened_values(self) -> None:
        settings = Settings(
            _env_file=None,
            appEnv="production",
            jwtSecret="super-secret-production-value",
            corsAllowedOriginPatterns="https://cms.example.com",
            trustedHosts="cms.example.com",
            bootstrapAdminEnabled=False,
            bootstrapSampleDataEnabled=False,
            autoInitializeSchema=False,
        )

        self.assertTrue(settings.isProduction)
