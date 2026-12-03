import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import db
from app.config import settings
from app.google_oauth import (
    create_oauth_flow,
    encrypt_refresh_token,
    validate_encryption_key,
)
from app.poller import poll_once

app = FastAPI(title="AI customer support")
security = HTTPBasic(auto_error=False)
OAUTH_STATE_COOKIE = "__Host-gmail-oauth-state"


def require_login(credentials: HTTPBasicCredentials | None = Depends(security)) -> None:
    valid = (
        credentials is not None
        and settings.dashboard_password != ""
        and secrets.compare_digest(credentials.username.encode(), settings.dashboard_username.encode())
        and secrets.compare_digest(credentials.password.encode(), settings.dashboard_password.encode())
    )
    if not valid:
        raise HTTPException(status_code=401, detail="Wrong username or password")


class EntryUpdate(BaseModel):
    title: str
    content: str


api = APIRouter(prefix="/api", dependencies=[Depends(require_login)])


@api.get("/login")
def login() -> dict:
    return {"ok": True}


@api.get("/events")
def events() -> list[dict]:
    return db.list_events()


@api.get("/tickets")
def tickets() -> list[dict]:
    return db.list_tickets()


@api.get("/tickets/{ticket_id}/messages")
def ticket_messages(ticket_id: int) -> list[dict]:
    return db.list_messages(ticket_id)


@api.get("/knowledge-base")
def knowledge_base() -> list[dict]:
    return db.list_knowledge_base()


@api.put("/knowledge-base/{entry_id}")
def update_entry(entry_id: int, update: EntryUpdate) -> dict:
    entry = db.update_knowledge_base_entry(entry_id, update.title, update.content)
    if entry is None:
        raise HTTPException(status_code=404, detail="Entry not found")
    return entry


@api.post("/poll")
def poll() -> dict:
    return {"messages": poll_once()}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/auth/google", dependencies=[Depends(require_login)], include_in_schema=False)
def google_auth_start() -> RedirectResponse:
    try:
        validate_encryption_key()
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    flow = create_oauth_flow()
    authorization_url, state = flow.authorization_url(
        access_type="offline",
        prompt="consent",
    )
    response = RedirectResponse(authorization_url)
    response.set_cookie(
        OAUTH_STATE_COOKIE,
        state,
        max_age=600,
        secure=True,
        httponly=True,
        samesite="lax",
        path="/",
    )
    return response


def _oauth_callback_response(content: str, status_code: int) -> HTMLResponse:
    response = HTMLResponse(content, status_code=status_code)
    response.delete_cookie(
        OAUTH_STATE_COOKIE,
        secure=True,
        httponly=True,
        samesite="lax",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/", include_in_schema=False)
def google_oauth_callback(request: Request) -> Response:
    query = request.query_params
    if not any(key in query for key in ("code", "state", "error")):
        if dashboard.exists():
            return FileResponse(dashboard / "index.html")
        return RedirectResponse("/docs")

    state = query.get("state", "")
    cookie_state = request.cookies.get(OAUTH_STATE_COOKIE, "")
    if not state or not cookie_state or not secrets.compare_digest(state, cookie_state):
        return _oauth_callback_response("Invalid or expired OAuth state.", status_code=400)

    if query.get("error"):
        return _oauth_callback_response(
            "Google authorization was canceled or denied.", status_code=400
        )

    code = query.get("code")
    if not code:
        return _oauth_callback_response("Google did not return an authorization code.", 400)

    flow = create_oauth_flow(state=state)
    flow.fetch_token(code=code)
    refresh_token = flow.credentials.refresh_token
    if not refresh_token:
        return _oauth_callback_response(
            "Google did not issue a refresh token. Retry the connection and grant access.",
            status_code=400,
        )

    db.save_google_refresh_token(encrypt_refresh_token(refresh_token))
    response = RedirectResponse("/?gmail_connected=1", status_code=303)
    response.delete_cookie(
        OAUTH_STATE_COOKIE,
        secure=True,
        httponly=True,
        samesite="lax",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return response


app.include_router(api)

# The built dashboard. Mounted last, so the API routes above take precedence.
dashboard = Path(__file__).resolve().parent.parent / "dashboard" / "dist"
if dashboard.exists():
    app.mount("/", StaticFiles(directory=dashboard, html=True), name="dashboard")
else:
    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> Response:
        return Response(status_code=204)
