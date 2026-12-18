import base64
import binascii
import hashlib
import hmac
import time
from urllib.parse import parse_qs, urlsplit

from fastapi import Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from app.config import settings

AUTH_COOKIE_NAME = "signalscout_session"
SESSION_TTL_SECONDS = 12 * 60 * 60

_LOGIN_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f6f7f9">
  <title>Sign in — SignalScout</title>
  <style>
    :root { color-scheme: light; font-family: Inter, ui-sans-serif, system-ui, sans-serif; color: #0f172a; background: #f6f7f9; }
    * { box-sizing: border-box; }
    body { display: grid; min-height: 100vh; place-items: center; margin: 0; padding: 24px; }
    main { width: min(100%, 380px); padding: 32px; border: 1px solid #e5e7eb; border-radius: 8px; background: #fff; }
    h1 { margin: 0 0 8px; font-size: 22px; }
    p { color: #64748b; font-size: 14px; }
    label { display: block; margin: 24px 0 8px; font-size: 13px; font-weight: 600; }
    input { width: 100%; height: 44px; padding: 0 12px; border: 1px solid #e5e7eb; border-radius: 6px; font: inherit; }
    button { width: 100%; height: 44px; margin-top: 16px; border: 0; border-radius: 6px; color: white; background: #047857; font: inherit; font-weight: 600; cursor: pointer; }
    .error { color: #dc2626; }
  </style>
</head>
<body>
  <main>
    <h1>SignalScout</h1>
    <p>Sign in to your private research workspace.</p>
    __ERROR__
    <form method="post" action="/login">
      <label for="password">Workspace password</label>
      <input id="password" name="password" type="password" minlength="16" maxlength="256" autocomplete="current-password" required autofocus>
      <button type="submit">Continue</button>
    </form>
  </main>
</body>
</html>"""


def validate_auth_settings() -> None:
    if not settings.auth_required:
        return
    if len(settings.app_password) < 16:
        raise RuntimeError("AUTH_REQUIRED needs APP_PASSWORD to be at least 16 characters.")
    if len(settings.app_session_secret) < 32:
        raise RuntimeError("AUTH_REQUIRED needs APP_SESSION_SECRET to be at least 32 characters.")


def _signing_key() -> bytes:
    return hmac.new(
        settings.app_session_secret.encode("utf-8"),
        settings.app_password.encode("utf-8"),
        hashlib.sha256,
    ).digest()


def _create_session_cookie() -> str:
    expires_at = str(int(time.time()) + SESSION_TTL_SECONDS).encode("ascii")
    signature = hmac.new(_signing_key(), expires_at, hashlib.sha256).digest()
    token = base64.urlsafe_b64encode(expires_at + b"." + signature)
    return token.rstrip(b"=").decode("ascii")


def _valid_session_cookie(token: str | None) -> bool:
    if not token:
        return False
    try:
        padded_token = token + "=" * (-len(token) % 4)
        decoded = base64.b64decode(padded_token, altchars=b"-_", validate=True)
        expires_at, signature = decoded.split(b".", 1)
        if int(expires_at) <= int(time.time()):
            return False
    except (ValueError, binascii.Error):
        return False
    expected = hmac.new(_signing_key(), expires_at, hashlib.sha256).digest()
    return hmac.compare_digest(signature, expected)


def _origin_is_same_origin(request: Request) -> bool:
    origin = request.headers.get("origin")
    if not origin:
        return True
    try:
        origin_parts = urlsplit(origin)
        request_parts = urlsplit(str(request.url))
    except ValueError:
        return False
    return (
        origin_parts.scheme == request_parts.scheme
        and origin_parts.scheme in {"http", "https"}
        and origin_parts.netloc.lower() == request_parts.netloc.lower()
    )


async def password_gate(request: Request, call_next) -> Response:
    if not settings.auth_required:
        return await call_next(request)

    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and not _origin_is_same_origin(request):
        return JSONResponse({"detail": "Cross-origin request rejected."}, status_code=403)

    if request.url.path in {"/health", "/login", "/logout"}:
        return await call_next(request)

    if _valid_session_cookie(request.cookies.get(AUTH_COOKIE_NAME)):
        return await call_next(request)

    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Authentication required."}, status_code=401)
    return RedirectResponse("/login", status_code=303)


def login_page() -> Response:
    if not settings.auth_required:
        return RedirectResponse("/", status_code=303)
    return HTMLResponse(_LOGIN_PAGE.replace("__ERROR__", ""))


async def login(request: Request) -> Response:
    if not settings.auth_required:
        return RedirectResponse("/", status_code=303)

    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/x-www-form-urlencoded":
        return Response(status_code=415)
    form = parse_qs((await request.body()).decode("utf-8", errors="replace"), keep_blank_values=True)
    password = form.get("password", [""])[0]
    if len(password) > 256 or not hmac.compare_digest(password, settings.app_password):
        return HTMLResponse(
            _LOGIN_PAGE.replace(
                "__ERROR__",
                '<p class="error" role="alert">Incorrect password.</p>',
            ),
            status_code=401,
        )

    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        AUTH_COOKIE_NAME,
        _create_session_cookie(),
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="strict",
        path="/",
    )
    return response


def logout() -> Response:
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(
        AUTH_COOKIE_NAME,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="strict",
        path="/",
    )
    return response
