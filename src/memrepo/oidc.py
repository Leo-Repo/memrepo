"""MaiMemo / Markji OIDC OAuth 2.0 client.

Implements the Authorization Code flow against the MaiMemo OIDC issuer:

    https://accounts.maimemo.com/oidc

Requirements (environment variables, keep out of git):

    MAIMEMO_CLIENT_ID       OIDC client id from the open platform
    MAIMEMO_CLIENT_SECRET   OIDC client secret (backend app only)
    MAIMEMO_REDIRECT_URI    login callback URL registered on the platform
    MAIMEMO_OIDC_ISSUER     default https://accounts.maimemo.com/oidc
    MAIMEMO_SCOPES          space-separated scopes, e.g.
                            "openid profile open.markji.content offline_access"

Token storage: a JSON file (default ~/.hermes/maimemo_tokens.json) holding
access_token / refresh_token / scope / expires_in / saved_at.

Operational notes learned from the platform:

- A refresh_token is only issued when the authorization request includes
  ``prompt=consent``; without it the server silently ignores offline_access.
- The server rotates refresh_token on every refresh; always persist the
  newly returned refresh_token.
- A refresh request must echo the originally granted scope.
"""
from __future__ import annotations

import contextlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX (Windows): degrade to no locking
    fcntl = None

DEFAULT_ISSUER = "https://accounts.maimemo.com/oidc"
DEFAULT_TOKEN_FILE = Path.home() / ".hermes" / "maimemo_tokens.json"
GRACE_SECONDS = 60


class OidcError(RuntimeError):
    """Raised when an OIDC operation fails."""


def load_dotenv(path: str | Path = ".env") -> None:
    """Load KEY=VALUE lines into os.environ without overriding existing values."""
    file_path = Path(path)
    if not file_path.exists():
        return
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


def _issuer() -> str:
    return os.environ.get("MAIMEMO_OIDC_ISSUER", DEFAULT_ISSUER).rstrip("/")


def _client_id() -> str:
    value = os.environ.get("MAIMEMO_CLIENT_ID", "").strip()
    if not value:
        raise OidcError("MAIMEMO_CLIENT_ID is not configured.")
    return value


def _client_secret() -> str:
    value = os.environ.get("MAIMEMO_CLIENT_SECRET", "").strip()
    if not value:
        raise OidcError("MAIMEMO_CLIENT_SECRET is not configured.")
    return value


def _redirect_uri() -> str:
    value = os.environ.get("MAIMEMO_REDIRECT_URI", "").strip()
    if not value:
        raise OidcError("MAIMEMO_REDIRECT_URI is not configured.")
    return value


def _scopes() -> str:
    return os.environ.get(
        "MAIMEMO_SCOPES",
        "openid profile open.markji.content offline_access",
    ).strip()


def _post_form(url: str, fields: dict[str, str]) -> dict[str, Any]:
    data = urllib.parse.urlencode(fields).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            payload = json.loads(exc.read().decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            payload = {"error": f"HTTP {exc.code}", "error_description": exc.reason}
        raise OidcError(f"OIDC HTTP {exc.code}: {json.dumps(payload, ensure_ascii=False)}") from exc


# ---------------------------------------------------------------- token store

def token_file_path() -> Path:
    return Path(os.environ.get("MAIMEMO_TOKEN_FILE", DEFAULT_TOKEN_FILE))


def _lock_path() -> Path:
    """Sidecar lock file guarding the token file against concurrent refresh races."""
    return Path(str(token_file_path()) + ".lock")


@contextlib.contextmanager
def token_lock():
    """Exclusive advisory lock around token read→refresh→write critical sections.

    Multiple sessions (feishu / weixin / lightclawbot / workbench) share one token
    file; without this lock they race on the single-use refresh_token and produce
    ``invalid_grant``. flock serializes the refresh so only one process rotates the
    token; the others re-read the fresh tokens afterwards.
    """
    if fcntl is None:  # pragma: no cover - non-POSIX fallback
        yield
        return
    path = _lock_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def save_tokens(payload: dict[str, Any]) -> dict[str, Any]:
    """Persist tokens, keeping the previous refresh_token if the server omitted it."""
    path = token_file_path()
    existing: dict[str, Any] = {}
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            existing = {}
    merged = dict(existing)
    merged.update(payload)
    if "refresh_token" not in payload:
        merged["refresh_token"] = existing.get("refresh_token")
    merged["saved_at"] = int(time.time())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    return merged


def load_tokens() -> dict[str, Any]:
    path = token_file_path()
    if not path.exists():
        raise OidcError("No saved tokens. Run the authorization flow first.")
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- OIDC flow

def build_auth_url() -> str:
    """Return the authorization URL. Includes prompt=consent so a refresh_token
    is actually issued (platform requirement)."""
    params = {
        "response_type": "code",
        "client_id": _client_id(),
        "redirect_uri": _redirect_uri(),
        "scope": _scopes(),
        "prompt": "consent",
        "state": secrets.token_urlsafe(16),
    }
    return f"{_issuer()}/auth?{urllib.parse.urlencode(params)}"


def exchange_code(code: str) -> dict[str, Any]:
    """Exchange an authorization code for tokens and persist them."""
    fields = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": _redirect_uri(),
        "client_id": _client_id(),
        "client_secret": _client_secret(),
    }
    with token_lock():
        payload = _post_form(f"{_issuer()}/token", fields)
        if "access_token" not in payload:
            raise OidcError(f"Token exchange failed: {json.dumps(payload, ensure_ascii=False)}")
        return save_tokens(payload)


def _needs_refresh(tokens: dict[str, Any]) -> bool:
    saved_at = int(tokens.get("saved_at", 0))
    expires_in = int(tokens.get("expires_in", 0))
    return bool(expires_in) and time.time() - saved_at > expires_in - GRACE_SECONDS


def _refresh_locked(tokens: dict[str, Any]) -> dict[str, Any]:
    """POST a refresh (lock already held) and persist the rotated tokens."""
    refresh_token = tokens.get("refresh_token", "")
    if not refresh_token:
        raise OidcError("No refresh_token saved; re-run the authorization flow.")
    fields = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": _client_id(),
        "client_secret": _client_secret(),
        "scope": tokens.get("scope", _scopes()),
    }
    payload = _post_form(f"{_issuer()}/token", fields)
    if "access_token" not in payload:
        raise OidcError(f"Token refresh failed: {json.dumps(payload, ensure_ascii=False)}")
    return save_tokens(payload)


def refresh_tokens(tokens: dict[str, Any] | None = None) -> dict[str, Any]:
    """Refresh the access token under the token lock."""
    with token_lock():
        return _refresh_locked(tokens or load_tokens())


def resolve_access_token() -> str:
    """Return a valid access token, refreshing when near expiry.

    Falls back to the legacy MAIMEMO_TOKEN environment variable when no OIDC
    tokens are stored (Route 1 personal token for quick validation).

    Refreshes are serialized by an advisory file lock so that concurrent
    sessions sharing one token file do not race the single-use refresh_token.
    """
    legacy = os.environ.get("MAIMEMO_TOKEN", "").strip()
    path = token_file_path()
    if not path.exists():
        if legacy:
            return legacy
        raise OidcError(
            "No MaiMemo credentials: set MAIMEMO_TOKEN or complete the OIDC "
            "authorization flow (see memrepo maimemo oidc-auth-url)."
        )
    try:
        tokens = load_tokens()
    except (json.JSONDecodeError, OSError):
        if legacy:
            return legacy
        raise
    access = tokens.get("access_token", "")
    if not access:
        raise OidcError("Saved tokens contain no access_token.")
    if _needs_refresh(tokens):
        with token_lock():
            # Re-read after acquiring the lock: another process may have already
            # refreshed while we waited. Only rotate the token if still stale.
            tokens = load_tokens()
            if _needs_refresh(tokens):
                tokens = _refresh_locked(tokens)
            return tokens["access_token"]
    return access
