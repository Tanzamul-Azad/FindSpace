"""Optional Turnstile checks. No third-party request is made without explicit configuration."""

import json
import re
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
from urllib.request import Request as OutboundRequest

from django.conf import settings
from django.core.checks import Error, register
from rest_framework.request import Request
from rest_framework.views import APIView

from .problems import ApiProblem
from .provider_health import service_window

_ENDPOINT = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


@register()
def check_turnstile(**kwargs: Any) -> list[Error]:
    public, private = settings.TURNSTILE_SITE_KEY, settings.TURNSTILE_SECRET_KEY
    if not public and not private:
        return []
    if not (
        re.fullmatch(r"[0-9A-Za-z_-]{8,128}", public)
        and re.fullmatch(r"[0-9A-Za-z_-]{8,256}", private)
        and public != private
    ):
        return [Error("Set both distinct Turnstile keys or leave both empty.", id="common.E001")]
    return []


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def _verify(token: str, action: str) -> None:
    if not 1 <= len(token) <= 2048 or not all(33 <= ord(c) <= 126 for c in token):
        raise ApiProblem(403, "CHECK_FAILED")
    request = OutboundRequest(
        _ENDPOINT,
        data=urlencode({"secret": settings.TURNSTILE_SECRET_KEY, "response": token}).encode(),
        method="POST",
    )
    try:
        with (
            service_window("turnstile"),
            build_opener(_NoRedirect).open(request, timeout=5) as response,
        ):
            raw = response.read(8193)
            if len(raw) > 8192 or response.status != 200:
                raise OSError
            result = json.loads(raw)
    except HTTPError as exc:
        exc.close()
        raise ApiProblem(503, "CHECK_UNAVAILABLE") from None
    except (OSError, ValueError, HTTPException, RecursionError):
        raise ApiProblem(503, "CHECK_UNAVAILABLE") from None
    host = urlsplit(settings.SITE_URL).hostname
    if not (
        isinstance(result, dict)
        and result.get("success") is True
        and host
        and result.get("hostname") == host
        and result.get("action") == action
    ):
        raise ApiProblem(403, "CHECK_FAILED")


class PublicFormView(APIView):
    """After CSRF and throttling, before creating any records or holding write locks."""

    challenge_action: str | None = None

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        super().initial(request, *args, **kwargs)
        if request.method != "POST" or not (
            settings.TURNSTILE_SITE_KEY or settings.TURNSTILE_SECRET_KEY
        ):
            return
        if check_turnstile():
            raise ApiProblem(503, "CHECK_UNAVAILABLE")
        action = self.challenge_action
        if action is None:
            return
        token = request.headers.get("X-Turnstile-Token")
        if token is None:
            raise ApiProblem(
                403, "CHECK_REQUIRED", siteKey=settings.TURNSTILE_SITE_KEY, action=action
            )
        _verify(token, action)
