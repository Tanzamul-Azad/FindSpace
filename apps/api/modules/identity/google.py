"""Sign-in with Google: OpenID Connect's authorization-code flow, run on the server.

The browser goes to Google and comes back with a one-time code; this server swaps the code for an
ID token over its own connection to Google. The client secret never reaches the browser. Three
values kept in the visitor's session tie the answer to the question: `state` (the same browser),
`nonce` (the same sign-in) and the PKCE verifier (the same code).
"""

import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from http.client import HTTPException
from typing import Any, TypedDict
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from common.provider_health import service_window

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105 (an address, not a password)
ISSUERS = ("https://accounts.google.com", "accounts.google.com")
CALLBACK_PATH = "/api/v1/auth/social/google/callback"
# How long someone may take on Google's pages.
FLOW_TTL = timedelta(minutes=15)
TIMEOUT_SECONDS = 8
MAX_RESPONSE_BYTES = 16_384


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


class GoogleError(Exception):
    """Google could not vouch for this sign-in. The message is for the log only."""


class Flow(TypedDict):
    """One sign-in on its way, kept in the visitor's session until Google sends them back."""

    state: str
    nonce: str
    verifier: str
    started: float
    lang: str
    next: str


@dataclass(frozen=True)
class GooglePerson:
    # Google's own id for the person; it stays the same when their email changes.
    subject: str
    # Set only when Google runs the mailbox, so nobody can claim someone else's address.
    email: str | None
    first_name: str


def available() -> bool:
    return all(
        value and all(33 <= ord(c) <= 126 for c in value)
        for value in (settings.GOOGLE_CLIENT_ID, settings.GOOGLE_CLIENT_SECRET)
    )


def callback_url() -> str:
    return f"{str(settings.SITE_URL).rstrip('/')}{CALLBACK_PATH}"


def begin(lang: str, next_path: str, now: datetime) -> tuple[str, Flow]:
    """Google's address to send the browser to, and what to remember until it comes back."""
    flow = Flow(
        state=secrets.token_urlsafe(32),
        nonce=secrets.token_urlsafe(32),
        verifier=secrets.token_urlsafe(64),
        started=now.timestamp(),
        lang=lang,
        next=next_path,
    )
    challenge = hashlib.sha256(flow["verifier"].encode()).digest()
    query = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": callback_url(),
        "response_type": "code",
        "scope": "openid email profile",
        "state": flow["state"],
        "nonce": flow["nonce"],
        "code_challenge": base64.urlsafe_b64encode(challenge).rstrip(b"=").decode(),
        "code_challenge_method": "S256",
        "hl": lang,
        # People share phones here: always let them choose which Google account.
        "prompt": "select_account",
    }
    return f"{AUTHORIZE_URL}?{urlencode(query)}", flow


def finish(flow: Flow, state: str, code: str, now: datetime) -> GooglePerson:
    """Who came back from Google. Raises GoogleError unless every check passes."""
    if not hmac.compare_digest(flow["state"].encode(), state.encode()):
        raise GoogleError("The state is not the one this browser started with.")
    if not 0 <= now.timestamp() - flow["started"] < FLOW_TTL.total_seconds():
        raise GoogleError("The sign-in took too long.")
    if not code:
        raise GoogleError("Google sent no code.")
    answer = _exchange(
        {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "code": code,
            "code_verifier": flow["verifier"],
            "grant_type": "authorization_code",
            "redirect_uri": callback_url(),
        }
    )
    return _person(_claims(answer.get("id_token")), flow["nonce"], now)


def _exchange(fields: dict[str, str]) -> dict[str, Any]:
    request = Request(TOKEN_URL, data=urlencode(fields).encode(), method="POST")
    try:
        with (
            service_window("google"),
            build_opener(_NoRedirect).open(request, timeout=TIMEOUT_SECONDS) as response,
        ):
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            if response.status != 200 or len(raw) > MAX_RESPONSE_BYTES:
                raise ValueError
            answer = json.loads(raw)
    except HTTPError as error:
        error.close()
        raise GoogleError("Google declined the token request.") from None
    except (OSError, HTTPException, ValueError, RecursionError):
        raise GoogleError("Google's token endpoint is unavailable.") from None
    if not isinstance(answer, dict):
        raise GoogleError("Google's answer was not an object.")
    return answer


def _claims(token: Any) -> dict[str, Any]:
    """The ID token's contents. It came straight from Google over TLS in answer to our own
    request, which OpenID Connect Core 3.1.3.7 accepts in place of checking its signature."""
    try:
        header, payload, signature = str(token).split(".")
        if not header or not signature:
            raise ValueError
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (ValueError, RecursionError) as error:
        raise GoogleError("The ID token cannot be read.") from error
    if not isinstance(claims, dict):
        raise GoogleError("The ID token holds no claims.")
    return claims


def _person(claims: dict[str, Any], nonce: str, now: datetime) -> GooglePerson:
    if claims.get("iss") not in ISSUERS:
        raise GoogleError("The ID token is not from Google.")
    client = settings.GOOGLE_CLIENT_ID
    if claims.get("aud") != client or claims.get("azp", client) != client:
        raise GoogleError("The ID token is for another app.")
    expires = claims.get("exp")
    if not isinstance(expires, int | float) or not now.timestamp() < expires < float("inf"):
        raise GoogleError("The ID token has expired.")
    returned_nonce = claims.get("nonce")
    if not (
        isinstance(returned_nonce, str)
        and returned_nonce.isascii()
        and hmac.compare_digest(returned_nonce, nonce)
    ):
        raise GoogleError("The ID token belongs to another sign-in.")
    subject = claims.get("sub")
    if (
        not isinstance(subject, str)
        or not 1 <= len(subject) <= 255
        or not all(33 <= ord(c) <= 126 for c in subject)
    ):
        raise GoogleError("The ID token names nobody.")
    name = claims.get("given_name")
    return GooglePerson(
        subject=subject,
        email=_vouched_email(claims),
        first_name=name.strip()[:40] if isinstance(name, str) and name.isprintable() else "",
    )


def _vouched_email(claims: dict[str, Any]) -> str | None:
    """The email, when Google itself runs the mailbox: a Gmail address, or a Workspace one (`hd`).
    For any other address Google only checked it once, perhaps long before it changed hands."""
    raw = claims.get("email")
    if not isinstance(raw, str) or claims.get("email_verified") is not True:
        return None
    email = raw.strip().lower()
    if len(email) > 254 or not email.isprintable():
        return None
    try:
        validate_email(email)
    except ValidationError:
        return None
    workspace = claims.get("hd")
    hosted = isinstance(workspace, str) and bool(workspace.strip())
    return email if hosted or email.endswith(("@gmail.com", "@googlemail.com")) else None
