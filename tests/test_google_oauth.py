import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlparse

os.environ.update(
    {
        "GOOGLE_CLIENT_ID": "test-client-id",
        "GOOGLE_CLIENT_SECRET": "test-client-secret",
        "DASHBOARD_USERNAME": "admin",
        "DASHBOARD_PASSWORD": "test-dashboard-password",
    }
)

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from psycopg import ProgrammingError

from app import db
from app.config import settings
from app.google_oauth import (
    create_oauth_flow,
    decrypt_refresh_token,
    encrypt_refresh_token,
    get_refresh_token,
)
from app.main import OAUTH_STATE_COOKIE, app


class GoogleOAuthTests(unittest.TestCase):
    def test_invalid_database_url_reports_reserved_character_guidance(self) -> None:
        with (
            patch.object(settings, "database_url", "invalid-database-url"),
            patch("app.db.psycopg.connect", side_effect=ProgrammingError("invalid URL")),
        ):
            with self.assertRaisesRegex(db.DatabaseConnectionError, "Percent-encode"):
                db.connect()

    def test_web_flow_uses_registered_root_callback(self) -> None:
        with patch.object(settings, "google_redirect_uri", "https://gettheworkdone.in/"):
            flow = create_oauth_flow()
            authorization_url, _ = flow.authorization_url(access_type="offline")

        self.assertEqual(
            parse_qs(urlparse(authorization_url).query)["redirect_uri"],
            ["https://gettheworkdone.in/"],
        )
        self.assertEqual(flow.client_type, "web")

    def test_refresh_token_round_trips_through_encryption(self) -> None:
        with patch.object(
            settings, "google_token_encryption_key", Fernet.generate_key().decode()
        ):
            encrypted = encrypt_refresh_token("refresh-token")
            self.assertNotEqual(encrypted, "refresh-token")
            self.assertEqual(decrypt_refresh_token(encrypted), "refresh-token")

    def test_oauth_start_requires_dashboard_authentication(self) -> None:
        client = TestClient(app, base_url="https://testserver")
        flow = Mock()
        flow.authorization_url.return_value = ("https://accounts.google.test/", "state-1")

        with patch("app.main.create_oauth_flow", return_value=flow):
            with patch.object(
                settings, "google_token_encryption_key", Fernet.generate_key().decode()
            ):
                unauthorized = client.get("/auth/google", follow_redirects=False)
                authorized = client.get(
                    "/auth/google",
                    auth=("admin", "test-dashboard-password"),
                    follow_redirects=False,
                )

        self.assertEqual(unauthorized.status_code, 401)
        self.assertEqual(authorized.status_code, 307)
        self.assertIn("Secure", authorized.headers["set-cookie"])
        self.assertIn(OAUTH_STATE_COOKIE, authorized.headers["set-cookie"])

    def test_oauth_start_requires_encryption_key(self) -> None:
        client = TestClient(app, base_url="https://testserver")
        with patch.object(settings, "google_token_encryption_key", ""):
            response = client.get(
                "/auth/google",
                auth=("admin", "test-dashboard-password"),
                follow_redirects=False,
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn("GOOGLE_TOKEN_ENCRYPTION_KEY", response.json()["detail"])

    def test_refresh_token_falls_back_when_database_is_unreachable(self) -> None:
        from app.db import DatabaseConnectionError

        with (
            patch("app.google_oauth.db.get_google_refresh_token", side_effect=DatabaseConnectionError("timeout")),
            patch.object(settings, "google_refresh_token", "fallback-refresh-token"),
        ):
            self.assertEqual(get_refresh_token(), "fallback-refresh-token")

    def test_refresh_token_reports_database_and_fallback_configuration(self) -> None:
        from app.db import DatabaseConnectionError

        with (
            patch("app.google_oauth.db.get_google_refresh_token", side_effect=DatabaseConnectionError("timeout")),
            patch.object(settings, "google_refresh_token", ""),
        ):
            with self.assertRaisesRegex(RuntimeError, "DATABASE_URL|GOOGLE_REFRESH_TOKEN"):
                get_refresh_token()

    def test_callback_rejects_missing_state_cookie(self) -> None:
        client = TestClient(app, base_url="https://testserver")
        response = client.get("/?code=authorization-code&state=state-1")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid or expired OAuth state", response.text)

    def test_callback_encrypts_and_persists_refresh_token(self) -> None:
        client = TestClient(app, base_url="https://testserver")
        flow = Mock()
        flow.credentials = SimpleNamespace(refresh_token="refresh-token")

        with (
            patch("app.main.create_oauth_flow", return_value=flow),
            patch("app.main.encrypt_refresh_token", return_value="encrypted-token"),
            patch("app.main.db.save_google_refresh_token") as save_token,
        ):
            response = client.get(
                "/?code=authorization-code&state=state-1",
                headers={"Cookie": f"{OAUTH_STATE_COOKIE}=state-1"},
                follow_redirects=False,
            )

        flow.fetch_token.assert_called_once_with(code="authorization-code")
        save_token.assert_called_once_with("encrypted-token")
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/?gmail_connected=1")


if __name__ == "__main__":
    unittest.main()
