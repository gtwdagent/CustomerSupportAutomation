import psycopg
from cryptography.fernet import Fernet, InvalidToken
from google_auth_oauthlib.flow import Flow

from app import db
from app.config import settings

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


def create_oauth_flow(state: str | None = None) -> Flow:
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.google_redirect_uri],
            }
        },
        scopes=SCOPES,
        state=state,
        redirect_uri=settings.google_redirect_uri,
    )
    return flow


def _fernet() -> Fernet:
    if not settings.google_token_encryption_key:
        raise RuntimeError("GOOGLE_TOKEN_ENCRYPTION_KEY must be configured.")
    return Fernet(settings.google_token_encryption_key.encode())


def validate_encryption_key() -> None:
    _fernet()


def encrypt_refresh_token(refresh_token: str) -> str:
    return _fernet().encrypt(refresh_token.encode()).decode()


def decrypt_refresh_token(encrypted_refresh_token: str) -> str:
    try:
        return _fernet().decrypt(encrypted_refresh_token.encode()).decode()
    except InvalidToken as exc:
        raise RuntimeError(
            "Unable to decrypt the stored Google token; verify GOOGLE_TOKEN_ENCRYPTION_KEY."
        ) from exc


def get_refresh_token() -> str:
    try:
        encrypted_refresh_token = db.get_google_refresh_token()
    except (db.DatabaseConnectionError, psycopg.Error) as exc:
        if settings.google_refresh_token:
            return settings.google_refresh_token
        raise RuntimeError(
            "The database is unreachable and GOOGLE_REFRESH_TOKEN is not configured. "
            "Fix DATABASE_URL or set GOOGLE_REFRESH_TOKEN as a fallback."
        ) from exc

    if encrypted_refresh_token:
        return decrypt_refresh_token(encrypted_refresh_token)
    if settings.google_refresh_token:
        return settings.google_refresh_token
    raise RuntimeError(
        "No Google refresh token is configured. Connect Gmail at /auth/google."
    )
